"""
Caption Analyzer Module

Analyzes TikTok captions and provides copywriting advice based on:
1. Scraped channel data (patterns from successful creators)
2. Best practices for TikTok copywriting
3. AI-powered analysis (optional, requires OpenAI API key)
"""

import json
import os
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


@dataclass
class CaptionAnalysis:
    """Results of caption analysis."""

    caption: str
    word_count: int
    character_count: int
    hashtag_count: int
    hashtags: list
    has_cta: bool
    has_hook: bool
    has_emoji: bool
    emoji_count: int
    readability_score: float
    issues: list
    suggestions: list
    score: int  # 0-100


class CaptionAnalyzer:
    """Analyzes captions and provides copywriting advice."""

    # Common TikTok CTAs
    CTA_PATTERNS = [
        r"\bfollow\b",
        r"\blike\b",
        r"\bcomment\b",
        r"\bshare\b",
        r"\bsave\b",
        r"\btag\b",
        r"\blink in bio\b",
        r"\bcheck out\b",
        r"\bswipe\b",
        r"\btap\b",
        r"\bclick\b",
        r"\bsubscribe\b",
        r"\bturn on\b",
        r"\blet me know\b",
        r"\btell me\b",
        r"\bdm me\b",
    ]

    # Hook indicators (questions, statements that grab attention)
    HOOK_PATTERNS = [
        r"^(did you know|have you ever|what if|imagine|stop|wait|pov|this is|here'?s)",
        r"\?$",  # Ends with question
        r"^[A-Z][^.!?]*\.\.\.",  # Suspenseful opening
        r"^\d+\s*(things?|ways?|tips?|reasons?|secrets?|hacks?)",  # List hooks
    ]

    def __init__(self, reference_data: Optional[dict] = None):
        """
        Initialize analyzer with optional reference data.

        Args:
            reference_data: Scraped channel data to use as reference
        """
        self.reference_data = reference_data
        self.reference_stats = self._calculate_reference_stats() if reference_data else None

    def _calculate_reference_stats(self) -> dict:
        """Calculate statistics from reference captions."""
        if not self.reference_data or "captions" not in self.reference_data:
            return {}

        captions = self.reference_data["captions"]
        if not captions:
            return {}

        # Calculate averages
        word_counts = [len(c.split()) for c in captions]
        char_counts = [len(c) for c in captions]
        hashtag_counts = [len(re.findall(r"#\w+", c)) for c in captions]

        # Find common hashtags
        all_hashtags = []
        for c in captions:
            all_hashtags.extend(re.findall(r"#\w+", c.lower()))
        common_hashtags = Counter(all_hashtags).most_common(20)

        # Find common words (excluding stopwords and hashtags)
        stopwords = {
            "the", "a", "an", "is", "are", "was", "were", "be", "been",
            "being", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "must", "shall",
            "can", "to", "of", "in", "for", "on", "with", "at", "by",
            "from", "as", "into", "through", "during", "before", "after",
            "above", "below", "between", "under", "again", "further",
            "then", "once", "here", "there", "when", "where", "why",
            "how", "all", "each", "few", "more", "most", "other", "some",
            "such", "no", "nor", "not", "only", "own", "same", "so",
            "than", "too", "very", "just", "and", "but", "if", "or",
            "because", "until", "while", "this", "that", "these", "those",
            "i", "me", "my", "myself", "you", "your", "it", "its", "we",
        }
        all_words = []
        for c in captions:
            words = re.findall(r"\b[a-z]+\b", c.lower())
            all_words.extend([w for w in words if w not in stopwords and len(w) > 2])
        common_words = Counter(all_words).most_common(30)

        return {
            "avg_word_count": sum(word_counts) / len(word_counts),
            "avg_char_count": sum(char_counts) / len(char_counts),
            "avg_hashtag_count": sum(hashtag_counts) / len(hashtag_counts),
            "max_word_count": max(word_counts),
            "min_word_count": min(word_counts),
            "common_hashtags": common_hashtags,
            "common_words": common_words,
            "total_captions": len(captions),
        }

    def analyze(self, caption: str) -> CaptionAnalysis:
        """
        Analyze a caption and return detailed analysis.

        Args:
            caption: The caption text to analyze

        Returns:
            CaptionAnalysis object with results
        """
        issues = []
        suggestions = []
        score = 100

        # Basic metrics
        word_count = len(caption.split())
        char_count = len(caption)
        hashtags = re.findall(r"#\w+", caption)
        hashtag_count = len(hashtags)

        # Emoji analysis
        emoji_pattern = re.compile(
            "["
            "\U0001F600-\U0001F64F"
            "\U0001F300-\U0001F5FF"
            "\U0001F680-\U0001F6FF"
            "\U0001F1E0-\U0001F1FF"
            "\U00002702-\U000027B0"
            "\U000024C2-\U0001F251"
            "]+",
            flags=re.UNICODE,
        )
        emojis = emoji_pattern.findall(caption)
        emoji_count = sum(len(e) for e in emojis)
        has_emoji = emoji_count > 0

        # CTA check
        has_cta = any(
            re.search(pattern, caption.lower()) for pattern in self.CTA_PATTERNS
        )

        # Hook check
        has_hook = any(
            re.search(pattern, caption.lower()) for pattern in self.HOOK_PATTERNS
        )

        # Readability (simple metric based on avg word length)
        words = caption.split()
        if words:
            avg_word_length = sum(len(w) for w in words) / len(words)
            readability_score = max(0, min(100, 100 - (avg_word_length - 4) * 10))
        else:
            readability_score = 0

        # --- Issue detection and scoring ---

        # Length issues
        if char_count == 0:
            issues.append("Caption is empty")
            score -= 50
        elif char_count < 10:
            issues.append("Caption is very short (under 10 characters)")
            suggestions.append("Consider adding more context or a hook to grab attention")
            score -= 20
        elif char_count > 2200:
            issues.append("Caption exceeds TikTok's 2200 character limit")
            suggestions.append("Shorten your caption to fit within the limit")
            score -= 30

        # Hashtag issues
        if hashtag_count == 0:
            issues.append("No hashtags used")
            suggestions.append(
                "Add 3-5 relevant hashtags to improve discoverability"
            )
            score -= 10
        elif hashtag_count > 10:
            issues.append(f"Too many hashtags ({hashtag_count})")
            suggestions.append(
                "Reduce to 3-5 targeted hashtags for better engagement"
            )
            score -= 10
        elif hashtag_count < 3:
            suggestions.append("Consider adding a few more relevant hashtags (aim for 3-5)")
            score -= 5

        # Hook analysis
        if not has_hook and word_count > 5:
            issues.append("Missing attention-grabbing hook")
            suggestions.append(
                "Start with a question, bold statement, or 'POV:' to hook viewers"
            )
            score -= 15

        # CTA analysis
        if not has_cta:
            suggestions.append(
                "Consider adding a call-to-action (e.g., 'Follow for more', 'Comment below')"
            )
            score -= 5

        # Compare with reference data if available
        if self.reference_stats:
            ref = self.reference_stats

            # Compare word count
            if word_count < ref["avg_word_count"] * 0.3:
                suggestions.append(
                    f"Your caption is shorter than the reference average "
                    f"({word_count} vs {ref['avg_word_count']:.0f} words)"
                )
            elif word_count > ref["avg_word_count"] * 2:
                suggestions.append(
                    f"Your caption is longer than the reference average "
                    f"({word_count} vs {ref['avg_word_count']:.0f} words)"
                )

            # Suggest common hashtags from reference
            if hashtag_count > 0 and ref.get("common_hashtags"):
                your_tags = set(h.lower() for h in hashtags)
                ref_tags = set(h[0] for h in ref["common_hashtags"][:10])
                missing_popular = ref_tags - your_tags
                if missing_popular:
                    suggestions.append(
                        f"Consider using popular hashtags from the reference: "
                        f"{', '.join(list(missing_popular)[:3])}"
                    )

        # Ensure score is within bounds
        score = max(0, min(100, score))

        return CaptionAnalysis(
            caption=caption,
            word_count=word_count,
            character_count=char_count,
            hashtag_count=hashtag_count,
            hashtags=hashtags,
            has_cta=has_cta,
            has_hook=has_hook,
            has_emoji=has_emoji,
            emoji_count=emoji_count,
            readability_score=readability_score,
            issues=issues,
            suggestions=suggestions,
            score=score,
        )

    def print_analysis(self, analysis: CaptionAnalysis):
        """Print analysis results in a formatted way."""
        # Score color
        if analysis.score >= 80:
            score_color = "green"
        elif analysis.score >= 60:
            score_color = "yellow"
        else:
            score_color = "red"

        # Header
        console.print(
            Panel(
                f"[bold]{analysis.caption[:100]}{'...' if len(analysis.caption) > 100 else ''}[/]",
                title="Caption Analysis",
                border_style="blue",
            )
        )

        # Metrics table
        table = Table(show_header=True, header_style="bold cyan")
        table.add_column("Metric", style="dim")
        table.add_column("Value")
        table.add_column("Status")

        table.add_row(
            "Score",
            f"[{score_color}]{analysis.score}/100[/]",
            self._get_score_emoji(analysis.score),
        )
        table.add_row(
            "Characters",
            str(analysis.character_count),
            "[green]OK[/]" if analysis.character_count <= 2200 else "[red]Too long[/]",
        )
        table.add_row("Words", str(analysis.word_count), "")
        table.add_row(
            "Hashtags",
            str(analysis.hashtag_count),
            "[green]OK[/]" if 3 <= analysis.hashtag_count <= 5 else "[yellow]Adjust[/]",
        )
        table.add_row(
            "Has Hook",
            "Yes" if analysis.has_hook else "No",
            "[green]Good[/]" if analysis.has_hook else "[yellow]Add one[/]",
        )
        table.add_row(
            "Has CTA",
            "Yes" if analysis.has_cta else "No",
            "[green]Good[/]" if analysis.has_cta else "[yellow]Consider[/]",
        )
        table.add_row("Emojis", str(analysis.emoji_count), "")
        table.add_row("Readability", f"{analysis.readability_score:.0f}/100", "")

        console.print(table)

        # Issues
        if analysis.issues:
            console.print("\n[bold red]Issues Found:[/]")
            for issue in analysis.issues:
                console.print(f"  [red]![/] {issue}")

        # Suggestions
        if analysis.suggestions:
            console.print("\n[bold yellow]Suggestions:[/]")
            for suggestion in analysis.suggestions:
                console.print(f"  [yellow]>[/] {suggestion}")

        # Hashtags used
        if analysis.hashtags:
            console.print(f"\n[bold]Hashtags:[/] {' '.join(analysis.hashtags)}")

    def _get_score_emoji(self, score: int) -> str:
        """Get emoji representation for score."""
        if score >= 90:
            return "[green]Excellent[/]"
        elif score >= 80:
            return "[green]Good[/]"
        elif score >= 70:
            return "[yellow]Fair[/]"
        elif score >= 60:
            return "[yellow]Needs Work[/]"
        else:
            return "[red]Poor[/]"

    def get_reference_insights(self) -> Optional[str]:
        """Get insights from reference data."""
        if not self.reference_stats:
            return None

        ref = self.reference_stats
        insights = []

        insights.append(f"Based on {ref['total_captions']} analyzed captions:")
        insights.append(f"  - Average caption length: {ref['avg_word_count']:.0f} words")
        insights.append(f"  - Average hashtags: {ref['avg_hashtag_count']:.1f}")

        if ref.get("common_hashtags"):
            top_tags = [h[0] for h in ref["common_hashtags"][:5]]
            insights.append(f"  - Top hashtags: {', '.join(top_tags)}")

        if ref.get("common_words"):
            top_words = [w[0] for w in ref["common_words"][:10]]
            insights.append(f"  - Common themes: {', '.join(top_words)}")

        return "\n".join(insights)


class AIAnalyzer:
    """AI-powered caption analysis using OpenAI."""

    def __init__(self, api_key: Optional[str] = None):
        """Initialize with OpenAI API key."""
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None

        if self.api_key:
            try:
                from openai import OpenAI

                self.client = OpenAI(api_key=self.api_key)
            except ImportError:
                console.print(
                    "[yellow]OpenAI package not installed. AI analysis unavailable.[/]"
                )

    def analyze_with_ai(
        self,
        caption: str,
        reference_captions: Optional[list] = None,
        context: str = "",
    ) -> str:
        """
        Get AI-powered analysis and suggestions.

        Args:
            caption: Caption to analyze
            reference_captions: Optional list of successful captions for context
            context: Additional context about the content

        Returns:
            AI-generated analysis and suggestions
        """
        if not self.client:
            return "AI analysis unavailable. Set OPENAI_API_KEY environment variable."

        # Build prompt
        system_prompt = """You are an expert TikTok copywriter and social media strategist.
Analyze the given caption and provide specific, actionable advice to improve engagement.

Focus on:
1. Hook strength - Does it grab attention in the first 2 seconds?
2. Emotional triggers - Does it evoke curiosity, FOMO, or relatability?
3. Call-to-action effectiveness
4. Hashtag strategy
5. Overall virality potential

Be specific and provide rewritten examples when helpful."""

        user_prompt = f"Analyze this TikTok caption:\n\n\"{caption}\"\n"

        if context:
            user_prompt += f"\nContent context: {context}\n"

        if reference_captions:
            user_prompt += "\nHere are some successful captions from the same niche for reference:\n"
            for i, ref in enumerate(reference_captions[:5], 1):
                user_prompt += f"{i}. \"{ref[:200]}\"\n"

        user_prompt += "\nProvide your analysis and specific suggestions for improvement."

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=1000,
                temperature=0.7,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"AI analysis error: {e}"

    def generate_caption_variations(
        self, caption: str, style: str = "engaging", count: int = 3
    ) -> list:
        """
        Generate alternative caption variations.

        Args:
            caption: Original caption
            style: Style of variations (engaging, funny, professional, viral)
            count: Number of variations to generate

        Returns:
            List of caption variations
        """
        if not self.client:
            return ["AI generation unavailable. Set OPENAI_API_KEY environment variable."]

        prompt = f"""Generate {count} alternative TikTok captions based on this original:

Original: "{caption}"

Style: {style}

Requirements:
- Keep under 150 characters for each
- Include relevant hashtags (3-5)
- Start with a strong hook
- Include a subtle CTA

Format each as a numbered list."""

        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=500,
                temperature=0.8,
            )

            # Parse response into list
            content = response.choices[0].message.content
            variations = []
            for line in content.split("\n"):
                line = line.strip()
                if line and (line[0].isdigit() or line.startswith("-")):
                    # Remove leading number/dash
                    cleaned = re.sub(r"^[\d\.\-\)\s]+", "", line).strip()
                    if cleaned:
                        variations.append(cleaned)

            return variations[:count] if variations else [content]
        except Exception as e:
            return [f"Generation error: {e}"]


def load_reference_data(username: str) -> Optional[dict]:
    """Load reference data from scraped file."""
    filepath = Path("data") / f"{username}_captions.json"
    if filepath.exists():
        with open(filepath, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def analyze_caption(
    caption: str,
    reference_username: Optional[str] = None,
    use_ai: bool = False,
) -> CaptionAnalysis:
    """
    Analyze a caption with optional reference data and AI.

    Args:
        caption: Caption to analyze
        reference_username: Username to load reference data from
        use_ai: Whether to include AI analysis

    Returns:
        CaptionAnalysis object
    """
    reference_data = None
    if reference_username:
        reference_data = load_reference_data(reference_username)

    analyzer = CaptionAnalyzer(reference_data=reference_data)
    analysis = analyzer.analyze(caption)

    return analysis
