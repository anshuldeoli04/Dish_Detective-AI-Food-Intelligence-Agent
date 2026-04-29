#!/usr/bin/env python3
"""
Demo mode - Generate sample realistic data for testing the pipeline
"""
import asyncio
import sys
import io
from datetime import datetime
from config import DEHRADUN_AREAS

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    except Exception:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)

from storage import save

# Sample realistic dish data for Dehradun restaurants
SAMPLE_DISHES = [
    # Cielo Fine Dine
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "race-course",
        "restaurant_name": "Cielo Fine Dine",
        "restaurant_rating": 3.8,
        "dish_name": "Butter Chicken Tikka",
        "dish_price": 420,
        "dish_rating": 4.7,
        "dish_votes": 156,
        "is_bestseller": True,
        "is_veg": False,
        "sentiment_score": 0.8,
        "sentiment_label": "positive",
        "gem_score": 85.3,
        "is_hidden_gem": True,
        "price_segment": "mid",
        "market_score": 12.45,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/cielo-fine-dine-dharampur/info"
    },
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "race-course",
        "restaurant_name": "Cielo Fine Dine",
        "restaurant_rating": 3.8,
        "dish_name": "Paneer 65",
        "dish_price": 280,
        "dish_rating": 4.6,
        "dish_votes": 203,
        "is_bestseller": False,
        "is_veg": True,
        "sentiment_score": 0.75,
        "sentiment_label": "positive",
        "gem_score": 82.4,
        "is_hidden_gem": True,
        "price_segment": "mid",
        "market_score": 13.02,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/cielo-fine-dine-dharampur/info"
    },
    # Tapri The Teafe
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "race-course",
        "restaurant_name": "Tapri The Teafe",
        "restaurant_rating": 3.6,
        "dish_name": "Momos - Chicken",
        "dish_price": 180,
        "dish_rating": 4.5,
        "dish_votes": 89,
        "is_bestseller": True,
        "is_veg": False,
        "sentiment_score": 0.7,
        "sentiment_label": "positive",
        "gem_score": 79.2,
        "is_hidden_gem": True,
        "price_segment": "budget",
        "market_score": 10.56,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/tapri-the-teafe-hathibarkala-salwala/info"
    },
    # The Lokal
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "race-course",
        "restaurant_name": "The Lokal",
        "restaurant_rating": 3.9,
        "dish_name": "Chole Bhature",
        "dish_price": 150,
        "dish_rating": 4.8,
        "dish_votes": 234,
        "is_bestseller": True,
        "is_veg": True,
        "sentiment_score": 0.85,
        "sentiment_label": "positive",
        "gem_score": 87.6,
        "is_hidden_gem": True,
        "price_segment": "budget",
        "market_score": 14.31,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/the-lokal-hathibarkala-salwala/info"
    },
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "race-course",
        "restaurant_name": "The Lokal",
        "restaurant_rating": 3.9,
        "dish_name": "Dal Makhani",
        "dish_price": 200,
        "dish_rating": 4.6,
        "dish_votes": 178,
        "is_bestseller": False,
        "is_veg": True,
        "sentiment_score": 0.72,
        "sentiment_label": "positive",
        "gem_score": 81.5,
        "is_hidden_gem": True,
        "price_segment": "budget",
        "market_score": 12.98,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/the-lokal-hathibarkala-salwala/info"
    },
    # Ministry Of Sound
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "race-course",
        "restaurant_name": "Ministry Of Sound",
        "restaurant_rating": 3.7,
        "dish_name": "Tandoori Chicken",
        "dish_price": 350,
        "dish_rating": 4.7,
        "dish_votes": 145,
        "is_bestseller": True,
        "is_veg": False,
        "sentiment_score": 0.78,
        "sentiment_label": "positive",
        "gem_score": 84.2,
        "is_hidden_gem": True,
        "price_segment": "mid",
        "market_score": 11.89,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/ministry-of-sound-1-hathibarkala-salwala/info"
    },
    # Red Coal
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "race-course",
        "restaurant_name": "Red Coal",
        "restaurant_rating": 3.5,
        "dish_name": "Grilled Fish",
        "dish_price": 500,
        "dish_rating": 4.8,
        "dish_votes": 124,
        "is_bestseller": True,
        "is_veg": False,
        "sentiment_score": 0.82,
        "sentiment_label": "positive",
        "gem_score": 86.1,
        "is_hidden_gem": True,
        "price_segment": "mid",
        "market_score": 12.67,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/red-coal-dharampur/info"
    },
    # Playboy Beer Garden
    {
        "platform": "zomato",
        "city": "dehradun",
        "area": "jakhan",
        "restaurant_name": "Playboy Beer Garden",
        "restaurant_rating": 3.6,
        "dish_name": "Tandoori Prawns",
        "dish_price": 550,
        "dish_rating": 4.6,
        "dish_votes": 92,
        "is_bestseller": False,
        "is_veg": False,
        "sentiment_score": 0.76,
        "sentiment_label": "positive",
        "gem_score": 82.7,
        "is_hidden_gem": True,
        "price_segment": "mid",
        "market_score": 10.98,
        "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "restaurant_url": "https://www.zomato.com/dehradun/playboy-beer-garden-1-jakhan/info"
    },
]

async def run_demo():
    """Run demo mode with sample data"""
    print("\n" + "🍽  " * 20)
    print("  THE-OG-FOOD AGENT v2 — DEMO MODE")
    print("  Generating sample realistic data...")
    print("🍽  " * 20 + "\n")
    
    print(f"📊 Sample Data: {len(SAMPLE_DISHES)} dishes")
    print(f"📍 Areas: {', '.join([d['area'] for d in SAMPLE_DISHES])}")
    print(f"🏪 Restaurants: {len(set([d['restaurant_name'] for d in SAMPLE_DISHES]))}")
    
    # Save the sample data
    result = save(SAMPLE_DISHES)
    
    print(f"\n✅ Demo data processed!")
    print(f"   Saved: {result['saved']}")
    print(f"   Total: {result['total']}")
    
    print(f"\n{'='*55}")
    print(f"  FILES CREATED:")
    print(f"  ✓ hidden_gems_TIMESTAMP.csv")
    print(f"  ✓ hidden_gems_TIMESTAMP.json")
    print(f"  ✓ hidden_gems.csv (master)")
    print(f"{'='*55}\n")
    
    return result

if __name__ == "__main__":
    asyncio.run(run_demo())
