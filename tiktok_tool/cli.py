"""
Command Line Interface for TikTok Caption Tool

Usage:
    python -m tiktok_tool scrape @username
    python -m tiktok_tool analyze "Your caption here"
    python -m tiktok_tool analyze "Your caption" --reference @username
"""

import json
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .analyzer import AIAnalyzer, CaptionAnalyzer, load_reference_data
from .scraper import TikTokScraper

app = typer.Typer(
    name="tiktok-tool",
    help="TikTok Caption Scraper and Analyzer - Scrape captions and get copywriting advice",
    add_completion=False,
)
console = Console()


@app.command()
def scrape(
    username: str = typer.Argument(..., help="TikTok username or profile URL"),
    max_videos: int = typer.Option(50, "--max", "-m", help="Maximum videos to scrape"),
    headless: bool = typer.Option(True, "--headless/--no-headless", help="Run browser in headless mode"),
    scroll_delay: float = typer.Option(2.0, "--delay", "-d", help="Delay between scrolls (seconds)"),
):
    """
    Scrape captions from a TikTok channel.

    Example:
        python -m tiktok_tool scrape @charlidamelio --max 100
    """
    console.print(Panel("[bold]TikTok Caption Scraper[/]", style="blue"))

    scraper = TikTokScraper(
        scroll_delay=scroll_delay,
        max_videos=max_videos,
        headless=headless,
    )

    try:
        result = scraper.scrape_channel(username)

        if "error" in result:
            console.print(f"[red]Error: {result['error']}[/]")
            raise typer.Exit(1)

        console.print("\n[bold green]Scraping Complete![/]")
        console.print(f"  Username: @{result['username']}")
        console.print(f"  Videos found: {result['total_videos_found']}")
        console.print(f"  Captions scraped: {result['total_captions_scraped']}")

        if result.get("profile_info"):
            info = result["profile_info"]
            if info.get("followers"):
                console.print(f"  Followers: {info['followers']}")

        output_file = Path("data") / f"{result['username']}_captions.json"
        console.print(f"\n[dim]Data saved to: {output_file}[/]")

    except Exception as e:
        console.print(f"[red]Error during scraping: {e}[/]")
        raise typer.Exit(1)


@app.command()
def analyze(
    caption: str = typer.Argument(..., help="Caption text to analyze"),
    reference: Optional[str] = typer.Option(
        None, "--reference", "-r", help="Reference username for comparison"
    ),
    ai: bool = typer.Option(False, "--ai", help="Include AI-powered analysis"),
    context: str = typer.Option("", "--context", "-c", help="Context about the content"),
):
    """
    Analyze a caption and get copywriting advice.

    Example:
        python -m tiktok_tool analyze "Check out this viral hack! #fyp #viral"
        python -m tiktok_tool analyze "My caption" --reference charlidamelio --ai
    """
    console.print(Panel("[bold]TikTok Caption Analyzer[/]", style="blue"))

    # Load reference data if provided
    reference_data = None
    if reference:
        reference_data = load_reference_data(reference.lstrip("@"))
        if reference_data:
            console.print(f"[green]Loaded reference data from @{reference}[/]")
        else:
            console.print(f"[yellow]No scraped data found for @{reference}. Run 'scrape' first.[/]")

    # Run analysis
    analyzer = CaptionAnalyzer(reference_data=reference_data)
    analysis = analyzer.analyze(caption)

    console.print()
    analyzer.print_analysis(analysis)

    # Show reference insights if available
    if reference_data:
        insights = analyzer.get_reference_insights()
        if insights:
            console.print(f"\n[bold cyan]Reference Insights:[/]")
            console.print(insights)

    # AI analysis if requested
    if ai:
        console.print("\n[bold magenta]AI Analysis:[/]")
        ai_analyzer = AIAnalyzer()
        reference_captions = reference_data.get("captions", [])[:5] if reference_data else None
        ai_result = ai_analyzer.analyze_with_ai(caption, reference_captions, context)
        console.print(ai_result)


@app.command()
def generate(
    caption: str = typer.Argument(..., help="Original caption to base variations on"),
    style: str = typer.Option("engaging", "--style", "-s", help="Style: engaging, funny, professional, viral"),
    count: int = typer.Option(3, "--count", "-n", help="Number of variations"),
):
    """
    Generate alternative caption variations using AI.

    Example:
        python -m tiktok_tool generate "My original caption" --style viral --count 5
    """
    console.print(Panel("[bold]Caption Generator[/]", style="magenta"))

    ai_analyzer = AIAnalyzer()
    variations = ai_analyzer.generate_caption_variations(caption, style, count)

    console.print(f"\n[bold]Original:[/] {caption}\n")
    console.print(f"[bold cyan]Generated Variations ({style} style):[/]")

    for i, var in enumerate(variations, 1):
        console.print(f"\n[bold]{i}.[/] {var}")


@app.command()
def stats(
    username: str = typer.Argument(..., help="Username to show stats for"),
):
    """
    Show statistics from scraped channel data.

    Example:
        python -m tiktok_tool stats charlidamelio
    """
    username = username.lstrip("@")
    data = load_reference_data(username)

    if not data:
        console.print(f"[red]No data found for @{username}. Run 'scrape' first.[/]")
        raise typer.Exit(1)

    console.print(Panel(f"[bold]Stats for @{username}[/]", style="blue"))

    # Profile info
    if data.get("profile_info"):
        info = data["profile_info"]
        console.print("\n[bold cyan]Profile Info:[/]")
        for key, value in info.items():
            console.print(f"  {key}: {value}")

    # Caption stats
    captions = data.get("captions", [])
    if captions:
        analyzer = CaptionAnalyzer(reference_data=data)
        insights = analyzer.get_reference_insights()
        if insights:
            console.print(f"\n[bold cyan]Caption Stats:[/]")
            console.print(insights)

    # Top performing captions (by engagement if available)
    videos = data.get("videos", [])
    if videos:
        console.print(f"\n[bold cyan]Sample Captions:[/]")
        for i, video in enumerate(videos[:5], 1):
            caption = video.get("caption", "")[:100]
            stats_info = video.get("stats", {})
            likes = stats_info.get("likes", "N/A")
            console.print(f"\n{i}. {caption}{'...' if len(video.get('caption', '')) > 100 else ''}")
            console.print(f"   [dim]Likes: {likes}[/]")


@app.command()
def compare(
    caption1: str = typer.Argument(..., help="First caption"),
    caption2: str = typer.Argument(..., help="Second caption"),
):
    """
    Compare two captions side by side.

    Example:
        python -m tiktok_tool compare "Caption A #fyp" "Caption B #viral"
    """
    console.print(Panel("[bold]Caption Comparison[/]", style="blue"))

    analyzer = CaptionAnalyzer()
    analysis1 = analyzer.analyze(caption1)
    analysis2 = analyzer.analyze(caption2)

    # Comparison table
    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Metric", style="dim")
    table.add_column("Caption 1")
    table.add_column("Caption 2")
    table.add_column("Winner")

    def get_winner(v1, v2, higher_better=True):
        if v1 == v2:
            return "[dim]Tie[/]"
        if higher_better:
            return "[green]1[/]" if v1 > v2 else "[green]2[/]"
        return "[green]1[/]" if v1 < v2 else "[green]2[/]"

    table.add_row(
        "Score",
        f"{analysis1.score}/100",
        f"{analysis2.score}/100",
        get_winner(analysis1.score, analysis2.score),
    )
    table.add_row(
        "Characters",
        str(analysis1.character_count),
        str(analysis2.character_count),
        "[dim]--[/]",
    )
    table.add_row(
        "Hashtags",
        str(analysis1.hashtag_count),
        str(analysis2.hashtag_count),
        "[dim]--[/]",
    )
    table.add_row(
        "Has Hook",
        "Yes" if analysis1.has_hook else "No",
        "Yes" if analysis2.has_hook else "No",
        get_winner(analysis1.has_hook, analysis2.has_hook),
    )
    table.add_row(
        "Has CTA",
        "Yes" if analysis1.has_cta else "No",
        "Yes" if analysis2.has_cta else "No",
        get_winner(analysis1.has_cta, analysis2.has_cta),
    )

    console.print("\n[bold]Caption 1:[/]")
    console.print(f"  {caption1[:80]}{'...' if len(caption1) > 80 else ''}")
    console.print("\n[bold]Caption 2:[/]")
    console.print(f"  {caption2[:80]}{'...' if len(caption2) > 80 else ''}")

    console.print()
    console.print(table)

    # Recommendation
    if analysis1.score > analysis2.score:
        console.print("\n[bold green]Recommendation:[/] Caption 1 scores higher")
    elif analysis2.score > analysis1.score:
        console.print("\n[bold green]Recommendation:[/] Caption 2 scores higher")
    else:
        console.print("\n[bold yellow]Recommendation:[/] Both captions score equally")


@app.command()
def list_channels():
    """
    List all scraped channels with saved data.
    """
    data_dir = Path("data")
    if not data_dir.exists():
        console.print("[yellow]No data directory found. Run 'scrape' first.[/]")
        raise typer.Exit(0)

    files = list(data_dir.glob("*_captions.json"))
    if not files:
        console.print("[yellow]No scraped channels found. Run 'scrape' first.[/]")
        raise typer.Exit(0)

    console.print(Panel("[bold]Scraped Channels[/]", style="blue"))

    table = Table(show_header=True, header_style="bold cyan")
    table.add_column("Username")
    table.add_column("Captions")
    table.add_column("Scraped At")
    table.add_column("File")

    for file in sorted(files):
        try:
            with open(file, "r") as f:
                data = json.load(f)
            table.add_row(
                f"@{data.get('username', 'unknown')}",
                str(data.get("total_captions_scraped", 0)),
                data.get("scraped_at", "unknown")[:10],
                str(file.name),
            )
        except Exception:
            continue

    console.print(table)


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()
