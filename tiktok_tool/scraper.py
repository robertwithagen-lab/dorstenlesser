"""
TikTok Caption Scraper Module

Scrapes captions/descriptions from TikTok user profiles using Playwright.
"""

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

console = Console()


class TikTokScraper:
    """Scrapes captions from TikTok user profiles."""

    def __init__(
        self,
        scroll_delay: float = 2.0,
        max_videos: int = 100,
        headless: bool = True,
    ):
        """
        Initialize the scraper.

        Args:
            scroll_delay: Seconds to wait between scrolls
            max_videos: Maximum number of videos to scrape
            headless: Run browser in headless mode
        """
        self.scroll_delay = scroll_delay
        self.max_videos = max_videos
        self.headless = headless
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)

    def _extract_username(self, url_or_username: str) -> str:
        """Extract username from URL or return as-is."""
        if "tiktok.com" in url_or_username:
            match = re.search(r"@([^/?]+)", url_or_username)
            if match:
                return match.group(1)
        return url_or_username.lstrip("@")

    def _build_profile_url(self, username: str) -> str:
        """Build TikTok profile URL from username."""
        return f"https://www.tiktok.com/@{username}"

    def scrape_channel(self, username_or_url: str) -> dict:
        """
        Scrape all captions from a TikTok channel.

        Args:
            username_or_url: TikTok username or profile URL

        Returns:
            Dictionary with channel info and captions
        """
        username = self._extract_username(username_or_url)
        profile_url = self._build_profile_url(username)

        console.print(f"[bold blue]Scraping TikTok channel:[/] @{username}")
        console.print(f"[dim]URL: {profile_url}[/]")

        captions = []
        video_data = []

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                viewport={"width": 1920, "height": 1080},
            )
            page = context.new_page()

            try:
                console.print("[yellow]Loading profile page...[/]")
                page.goto(profile_url, wait_until="networkidle", timeout=30000)
                time.sleep(3)

                # Check if profile exists
                if page.locator("text=Couldn't find this account").count() > 0:
                    console.print("[red]Error: Profile not found[/]")
                    browser.close()
                    return {"error": "Profile not found", "username": username}

                # Get profile stats if available
                profile_info = self._extract_profile_info(page, username)

                # Scroll and collect video links
                console.print("[yellow]Scrolling to load videos...[/]")
                video_links = self._scroll_and_collect_videos(page)

                console.print(f"[green]Found {len(video_links)} videos[/]")

                # Visit each video and extract caption
                with Progress(
                    SpinnerColumn(),
                    TextColumn("[progress.description]{task.description}"),
                    console=console,
                ) as progress:
                    task = progress.add_task(
                        f"Extracting captions from {len(video_links)} videos...",
                        total=len(video_links),
                    )

                    for i, video_url in enumerate(video_links):
                        if i >= self.max_videos:
                            break

                        try:
                            caption_data = self._extract_video_caption(page, video_url)
                            if caption_data:
                                video_data.append(caption_data)
                                captions.append(caption_data["caption"])
                            progress.update(task, advance=1)
                        except Exception as e:
                            console.print(f"[dim red]Error on video {i+1}: {e}[/]")
                            continue

            except PlaywrightTimeout:
                console.print("[red]Timeout loading profile[/]")
            except Exception as e:
                console.print(f"[red]Error: {e}[/]")
            finally:
                browser.close()

        result = {
            "username": username,
            "profile_url": profile_url,
            "scraped_at": datetime.now().isoformat(),
            "total_videos_found": len(video_links) if "video_links" in dir() else 0,
            "total_captions_scraped": len(captions),
            "profile_info": profile_info if "profile_info" in dir() else {},
            "videos": video_data,
            "captions": captions,
        }

        # Save to file
        output_file = self.data_dir / f"{username}_captions.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        console.print(f"[green]Saved {len(captions)} captions to {output_file}[/]")
        return result

    def _extract_profile_info(self, page, username: str) -> dict:
        """Extract profile information from the page."""
        info = {"username": username}

        try:
            # Try to get follower count
            followers_el = page.locator('[data-e2e="followers-count"]').first
            if followers_el.count() > 0:
                info["followers"] = followers_el.inner_text()

            # Try to get following count
            following_el = page.locator('[data-e2e="following-count"]').first
            if following_el.count() > 0:
                info["following"] = following_el.inner_text()

            # Try to get likes count
            likes_el = page.locator('[data-e2e="likes-count"]').first
            if likes_el.count() > 0:
                info["likes"] = likes_el.inner_text()

            # Try to get bio
            bio_el = page.locator('[data-e2e="user-bio"]').first
            if bio_el.count() > 0:
                info["bio"] = bio_el.inner_text()

        except Exception:
            pass

        return info

    def _scroll_and_collect_videos(self, page) -> list:
        """Scroll the page and collect video URLs."""
        video_links = set()
        last_count = 0
        no_new_count = 0

        while len(video_links) < self.max_videos and no_new_count < 3:
            # Find all video links
            links = page.locator('a[href*="/video/"]').all()
            for link in links:
                try:
                    href = link.get_attribute("href")
                    if href and "/video/" in href:
                        if not href.startswith("http"):
                            href = "https://www.tiktok.com" + href
                        video_links.add(href)
                except Exception:
                    continue

            # Check if we found new videos
            if len(video_links) == last_count:
                no_new_count += 1
            else:
                no_new_count = 0
            last_count = len(video_links)

            # Scroll down
            page.evaluate("window.scrollBy(0, 1000)")
            time.sleep(self.scroll_delay)

            if len(video_links) >= self.max_videos:
                break

        return list(video_links)[: self.max_videos]

    def _extract_video_caption(self, page, video_url: str) -> Optional[dict]:
        """Extract caption from a single video page."""
        try:
            page.goto(video_url, wait_until="domcontentloaded", timeout=15000)
            time.sleep(1.5)

            caption = ""
            hashtags = []

            # Try multiple selectors for caption
            caption_selectors = [
                '[data-e2e="browse-video-desc"]',
                '[data-e2e="video-desc"]',
                ".tiktok-j2a19r-SpanText",
                'span[class*="SpanText"]',
                'div[class*="DivContainer"] > span',
            ]

            for selector in caption_selectors:
                try:
                    el = page.locator(selector).first
                    if el.count() > 0:
                        caption = el.inner_text()
                        if caption:
                            break
                except Exception:
                    continue

            # Extract hashtags
            hashtag_pattern = r"#\w+"
            hashtags = re.findall(hashtag_pattern, caption)

            # Get video stats if available
            stats = {}
            try:
                likes_el = page.locator('[data-e2e="like-count"]').first
                if likes_el.count() > 0:
                    stats["likes"] = likes_el.inner_text()

                comments_el = page.locator('[data-e2e="comment-count"]').first
                if comments_el.count() > 0:
                    stats["comments"] = comments_el.inner_text()

                shares_el = page.locator('[data-e2e="share-count"]').first
                if shares_el.count() > 0:
                    stats["shares"] = shares_el.inner_text()
            except Exception:
                pass

            return {
                "video_url": video_url,
                "caption": caption,
                "hashtags": hashtags,
                "stats": stats,
            }

        except Exception as e:
            return None

    def load_scraped_data(self, username: str) -> Optional[dict]:
        """Load previously scraped data for a username."""
        filepath = self.data_dir / f"{username}_captions.json"
        if filepath.exists():
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        return None


def scrape_tiktok_channel(
    username_or_url: str,
    max_videos: int = 100,
    headless: bool = True,
) -> dict:
    """
    Convenience function to scrape a TikTok channel.

    Args:
        username_or_url: TikTok username or profile URL
        max_videos: Maximum videos to scrape
        headless: Run browser in headless mode

    Returns:
        Dictionary with scraped data
    """
    scraper = TikTokScraper(max_videos=max_videos, headless=headless)
    return scraper.scrape_channel(username_or_url)
