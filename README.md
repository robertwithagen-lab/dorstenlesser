# TikTok Caption Scraper & Analyzer

A tool to scrape TikTok channel captions and get AI-powered copywriting advice.

## Features

- **Scrape TikTok Channels**: Extract captions, hashtags, and engagement stats from any public TikTok profile
- **Caption Analysis**: Get detailed analysis of your captions including:
  - Hook strength detection
  - Call-to-action presence
  - Hashtag optimization
  - Readability score
  - Character/word count validation
- **Reference Comparison**: Compare your captions against successful creators
- **AI-Powered Advice**: Get AI suggestions for improving your captions (requires OpenAI API key)
- **Caption Generation**: Generate alternative caption variations

## Installation

```bash
# Clone the repository
git clone <repo-url>
cd dorstenlesser

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (required for scraping)
playwright install chromium
```

## Configuration

Copy `.env.example` to `.env` and configure:

```bash
cp .env.example .env
```

Edit `.env` to add your OpenAI API key (optional, for AI features):
```
OPENAI_API_KEY=your_key_here
```

## Usage

### 1. Scrape a TikTok Channel

```bash
# Scrape captions from a TikTok user
python -m tiktok_tool scrape @username

# Scrape with options
python -m tiktok_tool scrape @charlidamelio --max 100 --no-headless
```

Options:
- `--max, -m`: Maximum videos to scrape (default: 50)
- `--headless/--no-headless`: Run browser in headless mode (default: headless)
- `--delay, -d`: Delay between scrolls in seconds (default: 2.0)

### 2. Analyze a Caption

```bash
# Basic analysis
python -m tiktok_tool analyze "Check out this viral hack! #fyp #viral"

# Analyze with reference to a scraped channel
python -m tiktok_tool analyze "My caption here" --reference charlidamelio

# Include AI analysis
python -m tiktok_tool analyze "My caption" --ai --context "cooking tutorial"
```

Options:
- `--reference, -r`: Username to compare against
- `--ai`: Enable AI-powered analysis
- `--context, -c`: Additional context about the content

### 3. Generate Caption Variations

```bash
# Generate alternative captions
python -m tiktok_tool generate "My original caption" --style viral --count 5
```

Options:
- `--style, -s`: Style of variations (engaging, funny, professional, viral)
- `--count, -n`: Number of variations to generate

### 4. Compare Two Captions

```bash
python -m tiktok_tool compare "First caption #fyp" "Second caption #viral"
```

### 5. View Channel Statistics

```bash
# Show stats from scraped data
python -m tiktok_tool stats charlidamelio

# List all scraped channels
python -m tiktok_tool list-channels
```

## Analysis Metrics

The analyzer evaluates captions on:

| Metric | Description |
|--------|-------------|
| Score | Overall quality score (0-100) |
| Hook | Does it grab attention in first 2 seconds? |
| CTA | Contains call-to-action? |
| Hashtags | Number and relevance of hashtags |
| Length | Character count (TikTok limit: 2200) |
| Readability | How easy is it to read quickly? |

## Best Practices Detected

The tool checks for:

- Strong opening hooks (questions, "POV:", numbers)
- Call-to-actions (follow, like, comment, share)
- Optimal hashtag count (3-5 recommended)
- Character limit compliance
- Emoji usage

## Output Format

Scraped data is saved as JSON in the `data/` directory:

```json
{
  "username": "example",
  "profile_url": "https://www.tiktok.com/@example",
  "scraped_at": "2024-01-15T10:30:00",
  "total_captions_scraped": 50,
  "videos": [
    {
      "video_url": "https://...",
      "caption": "Caption text here #hashtag",
      "hashtags": ["#hashtag"],
      "stats": {"likes": "10K", "comments": "500"}
    }
  ],
  "captions": ["Caption 1", "Caption 2", ...]
}
```

## Programmatic Usage

```python
from tiktok_tool.scraper import TikTokScraper
from tiktok_tool.analyzer import CaptionAnalyzer, AIAnalyzer

# Scrape a channel
scraper = TikTokScraper(max_videos=50)
data = scraper.scrape_channel("@username")

# Analyze a caption
analyzer = CaptionAnalyzer(reference_data=data)
analysis = analyzer.analyze("Your caption here #fyp")

print(f"Score: {analysis.score}/100")
print(f"Issues: {analysis.issues}")
print(f"Suggestions: {analysis.suggestions}")

# AI analysis (requires API key)
ai = AIAnalyzer()
advice = ai.analyze_with_ai("Your caption", reference_captions=data['captions'])
print(advice)
```

## Notes

- TikTok may rate-limit or block scraping attempts. Use responsibly.
- The scraper uses Playwright with a realistic user agent to mimic browser behavior.
- Scraped data is cached locally to avoid repeated scraping.
- AI features require an OpenAI API key.

## License

MIT
