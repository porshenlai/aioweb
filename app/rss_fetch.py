from datetime import datetime, timezone
import json
import feedparser

# Popular financial RSS feed URLs
FINANCE_FEEDS = {
    "Yahoo Finance": "https://finance.yahoo.com/news/rssindex",
    "CNBC Top News": (
        "https://search.cnbc.com/rs/search/combinedcms/view.xml?partnerId=wrss01&id=100003114"
    ),
    "MarketWatch": "https://feeds.content.dowjones.io/public/rss/mw_topstories",
}


def fetch_todays_finance_news(feeds):
  today = datetime.now(timezone.utc).date()
  todays_articles = []

  for source, url in feeds.items():
    # Parse the RSS feed URL
    parsed_feed = feedparser.parse(url)

    for entry in parsed_feed.entries:
      # feedparser automatically converts dates into a 9-tuple (published_parsed)
      if hasattr(entry, "published_parsed") and entry.published_parsed:
        pub_date = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc).date()

        # Filter for articles published today (UTC)
        if pub_date == today:
          todays_articles.append({
              "source": source,
              "title": entry.get("title", "No Title"),
              "link": entry.get("link", ""),
              "published": entry.get("published", ""),
              "summary": entry.get("summary", ""),
          })

  return todays_articles


if __name__ == "__main__":
  news = fetch_todays_finance_news(FINANCE_FEEDS)
  print(f"Found {len(news)} finance articles for today.\n")

  for article in news[:5]:  # Preview the first 5
    print(f"[{article['source']}] {article['title']}")
    print(f"Link: {article['link']}\n")

  # Download/save the results locally
  filename = f"finance_news_{datetime.now().strftime('%Y-%m-%d')}.json"
  with open(filename, "w", encoding="utf-8") as f:
    json.dump(news, f, indent=4, ensure_ascii=False)

  print(f"Saved all articles to {filename}")
