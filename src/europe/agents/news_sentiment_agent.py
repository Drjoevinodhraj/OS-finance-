from typing import Dict, Any, List, Optional
import requests
import pandas as pd
from datetime import datetime, timedelta
import asyncio
import logging
import re
from textblob import TextBlob
from pydantic import BaseModel, Field
import os

from src.europe.agents.base_agent import BaseAgent, AgentState


class NewsSentimentState(AgentState):
    cached_news: Dict[str, Any] = Field(default_factory=dict)
    news_sources: List[str] = Field(default_factory=lambda: ["newsapi"])
    last_cache_update: Optional[datetime] = None
    cache_duration: int = 3600


class NewsSentimentAgent(BaseAgent):
    def __init__(self, agent_id: str = "news_sentiment_agent", api_key: str = None):
        super().__init__(agent_id, "news_sentiment")
        self.state = NewsSentimentState(agent_id=agent_id, agent_type="news_sentiment")
        self.logger = logging.getLogger(__name__)
        self.api_key = api_key or os.getenv("NEWS_API_KEY")
        if not self.api_key:
            self.logger.warning("No NewsAPI key provided. Using dummy data.")

    async def run(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        self.update_status("running")
        try:
            query = input_data.get("query", "")
            symbols = input_data.get("symbols", [])
            days = input_data.get("days", 7)
            if symbols and not query:
                query = " OR ".join(symbols)
            self.state.add_message("system", f"Fetching news for query: {query}")
            articles = await self.fetch_news(query, days)
            self.state.add_message("system", "Analyzing sentiment")
            sentiment_results = await self.analyze_sentiment(articles)
            self.update_status("idle")
            return {"status": "success", "data": sentiment_results}
        except Exception as e:
            self.logger.error(f"Error in news sentiment agent: {str(e)}")
            self.update_status("error")
            self.state.add_message("system", f"Error: {str(e)}")
            return {"status": "error", "message": str(e)}

    async def process(self, query: str) -> Dict[str, Any]:
        self.update_status("processing")
        self.state.add_message("user", query)
        symbols = re.findall(r'\b[A-Z]{1,5}\b', query.upper())
        days = 7
        if "today" in query.lower(): days = 1
        elif "week" in query.lower(): days = 7
        elif "month" in query.lower(): days = 30
        search_query = " OR ".join(symbols) if symbols else query
        try:
            articles = await self.fetch_news(search_query, days)
            sentiment_results = await self.analyze_sentiment(articles)
            response = {"status": "success", "data": sentiment_results, "query": search_query, "days": days, "symbols": symbols}
        except Exception as e:
            response = {"status": "error", "message": str(e)}
        self.state.add_message("assistant", response)
        self.update_status("idle")
        return response

    async def fetch_news(self, query: str, days: int = 7) -> List[Dict[str, Any]]:
        cache_key = f"{query}_{days}"
        if (cache_key in self.state.cached_news and
            self.state.last_cache_update and
            (datetime.now() - self.state.last_cache_update).total_seconds() < self.state.cache_duration):
            return self.state.cached_news[cache_key]

        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            from_date = start_date.strftime("%Y-%m-%d")
            to_date = end_date.strftime("%Y-%m-%d")

            if self.api_key and "newsapi" in self.state.news_sources:
                self.logger.info(f"Fetching news from NewsAPI for query: {query}")
                url = "https://newsapi.org/v2/everything"
                params = {"q": query, "from": from_date, "to": to_date, "language": "en", "sortBy": "publishedAt", "apiKey": self.api_key}
                response = requests.get(url, params=params)
                data = response.json()
                if response.status_code == 200 and data.get("status") == "ok":
                    articles = data.get("articles", [])
                else:
                    self.logger.error(f"NewsAPI error: {data.get('message', 'Unknown')}")
                    articles = self._generate_dummy_news(query, days)
            else:
                articles = self._generate_dummy_news(query, days)

            self.state.cached_news[cache_key] = articles
            self.state.last_cache_update = datetime.now()
            return articles
        except Exception as e:
            self.logger.error(f"Error fetching news: {str(e)}")
            return []

    async def analyze_sentiment(self, articles: List[Dict[str, Any]]) -> Dict[str, Any]:
        if not articles:
            return {"overall_sentiment": "neutral", "sentiment_score": 0, "article_count": 0,
                    "sentiment_distribution": {"positive": 0, "neutral": 0, "negative": 0}, "articles": []}

        processed_articles = []
        sentiment_scores = []

        for article in articles:
            text = f"{article.get('title', '')} {article.get('description', '')}"
            blob = TextBlob(text)
            sentiment_score = blob.sentiment.polarity
            sentiment = "positive" if sentiment_score > 0.1 else ("negative" if sentiment_score < -0.1 else "neutral")
            processed_articles.append({
                "title": article.get("title", ""),
                "source": article.get("source", {}).get("name", "Unknown"),
                "published_at": article.get("publishedAt", ""),
                "url": article.get("url", ""),
                "sentiment": sentiment,
                "sentiment_score": sentiment_score
            })
            sentiment_scores.append(sentiment_score)

        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
        overall_sentiment = "positive" if avg_sentiment > 0.1 else ("negative" if avg_sentiment < -0.1 else "neutral")

        processed_articles.sort(key=lambda x: x["sentiment_score"], reverse=True)

        return {
            "overall_sentiment": overall_sentiment,
            "sentiment_score": avg_sentiment,
            "article_count": len(processed_articles),
            "sentiment_distribution": {
                "positive": len([a for a in processed_articles if a["sentiment"] == "positive"]),
                "neutral": len([a for a in processed_articles if a["sentiment"] == "neutral"]),
                "negative": len([a for a in processed_articles if a["sentiment"] == "negative"])
            },
            "articles": processed_articles
        }

    def _generate_dummy_news(self, query: str, days: int) -> List[Dict[str, Any]]:
        symbols = re.findall(r'\b[A-Z]{1,5}\b', query.upper())
        symbol = symbols[0] if symbols else "AAPL"
        end_date = datetime.now()
        articles = []

        companies = {
            "SAP.DE": "SAP SE", "MC.PA": "LVMH", "AZN.L": "AstraZeneca",
            "NOVO-B.CO": "Novo Nordisk", "SIE.DE": "Siemens", "SAN.MC": "Banco Santander",
            "AAPL": "Apple Inc", "MSFT": "Microsoft"
        }
        company = companies.get(symbol, symbol)

        for i in range(min(days, 7)):
            date = end_date - timedelta(days=i)
            date_str = date.strftime("%Y-%m-%dT%H:%M:%SZ")

            articles.append({
                "source": {"id": "bloomberg", "name": "Bloomberg"},
                "author": "John Smith",
                "title": f"{company} Reports Strong Quarterly Results, Exceeding Expectations",
                "description": f"{company} reported quarterly earnings that beat analyst expectations, driven by strong European market performance and strategic growth initiatives.",
                "url": "https://www.bloomberg.com/example",
                "urlToImage": "https://example.com/image.jpg",
                "publishedAt": date_str,
                "content": "Full content here..."
            })

            articles.append({
                "source": {"id": "reuters", "name": "Reuters"},
                "author": "Jane Doe",
                "title": f"{company} Announces New European Expansion Strategy",
                "description": f"{company} has announced plans to expand operations across European markets, in line with strategic growth objectives and regulatory developments.",
                "url": "https://www.reuters.com/example",
                "urlToImage": "https://example.com/image2.jpg",
                "publishedAt": date_str,
                "content": "Full content here..."
            })

            if i % 3 == 0:
                articles.append({
                    "source": {"id": "wsj", "name": "Wall Street Journal"},
                    "author": "Robert Johnson",
                    "title": f"{company} Faces Regulatory Review in EU Markets",
                    "description": f"European regulators are examining {company}'s business practices in the region, which could potentially impact operations or lead to policy adjustments.",
                    "url": "https://www.wsj.com/example",
                    "urlToImage": "https://example.com/image3.jpg",
                    "publishedAt": date_str,
                    "content": "Full content here..."
                })

        return articles

    def clear_cache(self):
        self.state.cached_news = {}
        self.state.last_cache_update = None
