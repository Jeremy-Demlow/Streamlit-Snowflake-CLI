#!/usr/bin/env python3
"""
Netflix-like Streaming Data Generation - REALISTIC VERSION
Creates realistic sample data with narrative elements and patterns.

Uses shared/snowflake_connection.py for robust connection management.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np
from faker import Faker
from datetime import datetime, timedelta, date
import random
import logging

# Add shared directory to path
sys.path.insert(0, str(Path(__file__).parent / 'shared'))

from snowflake_connection import SnowflakeConnection

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Faker with multiple locales for diversity
fake = Faker(['en_US', 'en_GB', 'en_CA', 'en_AU'])
Faker.seed(42)
np.random.seed(42)
random.seed(42)

class StreamingPlatformDataGenerator:
    """Generates realistic Netflix-like streaming platform data"""
    
    def __init__(self, num_movies=1000, num_users=500, num_events=10000):
        self.num_movies = num_movies
        self.num_users = num_users
        self.num_events = num_events
        
        # Realistic genre distributions (based on Netflix patterns)
        self.genres = {
            'Drama': 0.18,
            'Comedy': 0.16,
            'Action': 0.14,
            'Thriller': 0.12,
            'Romance': 0.10,
            'Sci-Fi': 0.08,
            'Horror': 0.08,
            'Documentary': 0.06,
            'Animation': 0.05,
            'Fantasy': 0.03
        }
        
        # Country distributions (realistic streaming market)
        self.countries = {
            'United States': 0.30,
            'United Kingdom': 0.12,
            'Canada': 0.10,
            'Australia': 0.08,
            'Germany': 0.07,
            'France': 0.06,
            'Brazil': 0.05,
            'Mexico': 0.04,
            'Spain': 0.04,
            'Italy': 0.04,
            'Japan': 0.03,
            'South Korea': 0.03,
            'India': 0.02,
            'Netherlands': 0.01,
            'Sweden': 0.01
        }
        
        self.subscription_tiers = {
            'Basic': 0.45,
            'Standard': 0.40,
            'Premium': 0.15
        }
        
        self.device_types = {
            'Smart TV': 0.40,
            'Mobile': 0.30,
            'Desktop': 0.15,
            'Tablet': 0.10,
            'Gaming Console': 0.05
        }
        
        self.quality_options = {
            '4K': 0.15,
            'HD': 0.50,
            'SD': 0.25,
            'Auto': 0.10
        }
        
        # Popular movie title patterns by genre
        self.action_titles = [
            ['Steel', 'Shadow', 'Thunder', 'Phoenix', 'Falcon', 'Venom', 'Titanium', 'Iron'],
            ['Strike', 'Force', 'Protocol', 'Mission', 'Operation', 'Rising', 'Dawn', 'Night']
        ]
        
        self.comedy_titles = [
            ['Crazy', 'Hilarious', 'Ridiculous', 'Absurd', 'Wild', 'Silly', 'Mad'],
            ['Adventure', 'Vacation', 'Wedding', 'Family', 'Party', 'Date', 'Holiday']
        ]
        
        self.drama_cities = [
            'New York', 'Los Angeles', 'London', 'Paris', 'Tokyo', 'Rome', 
            'Mumbai', 'Berlin', 'Toronto', 'Sydney'
        ]
        
    def _weighted_choice(self, choices: dict) -> str:
        """Make a weighted random choice from a dictionary"""
        items = list(choices.keys())
        weights = list(choices.values())
        return np.random.choice(items, p=weights)
    
    def generate_realistic_title(self, genre: str) -> str:
        """Generate realistic movie/show titles based on genre"""
        if genre == 'Action':
            return f"{random.choice(self.action_titles[0])} {random.choice(self.action_titles[1])}"
        elif genre == 'Comedy':
            return f"The {random.choice(self.comedy_titles[0])} {random.choice(self.comedy_titles[1])}"
        elif genre == 'Drama':
            return f"{random.choice(['Love', 'Life', 'Hope', 'Dreams', 'Time'])} in {random.choice(self.drama_cities)}"
        elif genre == 'Horror':
            return f"The {fake.word().title()} {random.choice(['Curse', 'Terror', 'Nightmare', 'Haunting', 'Legacy'])}"
        elif genre == 'Sci-Fi':
            return f"{fake.word().title()} {random.choice(['Galaxy', 'Station', 'Planet', 'Odyssey', 'Wars'])}"
        elif genre == 'Thriller':
            return f"{random.choice(['Dark', 'Silent', 'Final', 'Last'])} {random.choice(['Truth', 'Secret', 'Witness', 'Hour'])}"
        elif genre == 'Romance':
            return f"{random.choice(['Eternal', 'Perfect', 'Lost', 'Found'])} {random.choice(['Love', 'Heart', 'Soul', 'Kiss'])}"
        elif genre == 'Documentary':
            return f"{random.choice(['Inside', 'Behind', 'The Story of', 'Uncovering'])} {fake.company().split()[0]}"
        elif genre == 'Animation':
            return f"{fake.first_name()} and the {random.choice(['Kingdom', 'Adventure', 'Quest', 'Journey'])}"
        else:  # Fantasy
            return f"{random.choice(['Chronicles', 'Tales', 'Legends'])} of {fake.word().title()}"
    
    def generate_movies(self) -> pd.DataFrame:
        """Generate realistic movie catalog"""
        logger.info(f"Generating {self.num_movies} movies/shows with realistic titles...")
        
        movies = []
        for i in range(self.num_movies):
            genre = self._weighted_choice(self.genres)
            content_type = 'Movie' if random.random() < 0.60 else 'TV Show'  # 60% movies, 40% TV
            
            movie = {
                'title': self.generate_realistic_title(genre),
                'genre': genre,
                'release_year': random.randint(2015, 2024),
                'duration_minutes': random.randint(80, 180) if content_type == 'Movie' else random.randint(30, 60),
                'content_type': content_type,
                'rating': random.choice(['G', 'PG', 'PG-13', 'R', 'TV-MA', 'TV-14']),
                'description': fake.text(max_nb_chars=150)
            }
            movies.append(movie)
        
        df = pd.DataFrame(movies)
        logger.info(f"✅ Generated {len(df)} movies/shows")
        logger.info(f"   Content split: {dict(df['content_type'].value_counts())}")
        logger.info(f"   Top genres: {dict(df['genre'].value_counts().head(3))}")
        return df
    
    def generate_users(self) -> pd.DataFrame:
        """Generate realistic user profiles"""
        logger.info(f"Generating {self.num_users} users...")
        
        users = []
        for i in range(self.num_users):
            country = self._weighted_choice(self.countries)
            
            user = {
                'username': fake.user_name() + str(random.randint(1000, 9999)),
                'email': fake.email(),
                'country': country,
                'subscription_tier': self._weighted_choice(self.subscription_tiers),
                'joined_date': fake.date_between(start_date='-2y', end_date='today'),
                'is_active': random.random() > 0.05  # 95% active rate
            }
            users.append(user)
        
        df = pd.DataFrame(users)
        logger.info(f"✅ Generated {len(df)} users")
        logger.info(f"   Top countries: {dict(df['country'].value_counts().head(3))}")
        logger.info(f"   Subscription split: {dict(df['subscription_tier'].value_counts())}")
        return df
    
    def generate_viewing_events(self, movie_ids: list, user_ids: list) -> pd.DataFrame:
        """Generate realistic viewing patterns"""
        logger.info(f"Generating {self.num_events} viewing events with realistic patterns...")
        
        events = []
        start_date = datetime.now() - timedelta(days=180)  # 6 months
        
        # Some movies are "popular" - they get more views
        popular_movies = random.sample(movie_ids, k=int(len(movie_ids) * 0.10))  # Top 10%
        
        # Some users are "power users" - they watch more
        power_users = random.sample(user_ids, k=int(len(user_ids) * 0.20))  # Top 20%
        
        for i in range(self.num_events):
            if (i + 1) % 2000 == 0:
                logger.info(f"   Progress: {i+1}/{self.num_events}...")
            
            # Select movie (bias toward popular ones)
            if random.random() < 0.30:  # 30% chance of popular movie
                movie_id = random.choice(popular_movies)
            else:
                movie_id = random.choice(movie_ids)
            
            # Select user (bias toward power users)
            if random.random() < 0.40:  # 40% chance of power user
                user_id = random.choice(power_users)
            else:
                user_id = random.choice(user_ids)
            
            # Generate timestamp with realistic patterns (more views on weekends)
            timestamp = fake.date_time_between(start_date=start_date, end_date='now')
            if timestamp.weekday() >= 5:  # Weekend
                timestamp = timestamp.replace(hour=random.randint(10, 23), minute=random.randint(0, 59))
            else:  # Weekday (more evening views)
                timestamp = timestamp.replace(hour=random.randint(18, 23), minute=random.randint(0, 59))
            
            # Convert to string format for Snowflake compatibility
            timestamp_str = timestamp.strftime('%Y-%m-%d %H:%M:%S')
            
            # Watch duration varies by engagement
            watch_duration = random.randint(10, 180)
            completed = watch_duration > 60 and random.random() < 0.75  # More likely to complete if watched > 1hr
            
            event = {
                'user_id': user_id,
                'movie_id': movie_id,
                'view_timestamp': timestamp_str,  # Use string format
                'watch_duration_minutes': watch_duration,
                'completed': completed,
                'device_type': self._weighted_choice(self.device_types),
                'quality': self._weighted_choice(self.quality_options)
            }
            events.append(event)
        
        df = pd.DataFrame(events)
        logger.info(f"✅ Generated {len(df)} viewing events")
        logger.info(f"   Completion rate: {df['completed'].mean() * 100:.1f}%")
        logger.info(f"   Device split: {dict(df['device_type'].value_counts().head(3))}")
        return df
    
    def load_to_snowflake(self, movies_df, users_df, events_df):
        """Load data to Snowflake using shared connection"""
        logger.info("\n📡 Connecting to Snowflake...")
        
        try:
            conn = SnowflakeConnection.from_snow_cli('streamlit')
            logger.info(f"✅ Connected: {conn.current_database}.{conn.current_schema}")
            
            # Load movies
            logger.info(f"\n📤 Loading {len(movies_df)} movies...")
            movies_df.columns = movies_df.columns.str.upper()
            conn.session.write_pandas(
                movies_df,
                table_name="MOVIES",
                auto_create_table=False,
                overwrite=False
            )
            logger.info("✅ Movies loaded")
            
            # Load users
            logger.info(f"\n📤 Loading {len(users_df)} users...")
            users_df.columns = users_df.columns.str.upper()
            conn.session.write_pandas(
                users_df,
                table_name="USERS",
                auto_create_table=False,
                overwrite=False
            )
            logger.info("✅ Users loaded")
            
            # Get IDs from Snowflake
            logger.info("\n🔍 Retrieving IDs...")
            movie_ids_result = conn.fetch("SELECT movie_id FROM MOVIES")
            movie_ids = [row[0] for row in movie_ids_result]
            logger.info(f"✅ Retrieved {len(movie_ids)} movie IDs")
            
            user_ids_result = conn.fetch("SELECT user_id FROM USERS WHERE is_active = TRUE")
            user_ids = [row[0] for row in user_ids_result]
            logger.info(f"✅ Retrieved {len(user_ids)} active user IDs")
            
            # Generate viewing events with actual IDs
            logger.info("\n📺 Generating viewing events with realistic patterns...")
            events_df = self.generate_viewing_events(movie_ids, user_ids)
            
            # Load viewing events in batches
            logger.info(f"\n📤 Loading {len(events_df)} viewing events...")
            BATCH_SIZE = 1000
            num_batches = (len(events_df) + BATCH_SIZE - 1) // BATCH_SIZE
            
            events_df.columns = events_df.columns.str.upper()
            
            for i in range(0, len(events_df), BATCH_SIZE):
                batch = events_df.iloc[i:i+BATCH_SIZE]
                batch_num = (i // BATCH_SIZE) + 1
                
                conn.session.write_pandas(
                    batch,
                    table_name="VIEWING_EVENTS",
                    auto_create_table=False,
                    overwrite=False
                )
                logger.info(f"   Batch {batch_num}/{num_batches}: {len(batch)} rows loaded")
            
            logger.info("✅ All viewing events loaded")
            
            # Verify and query data
            logger.info("\n" + "="*60)
            logger.info("DATA VERIFICATION")
            logger.info("="*60)
            
            # Count verification
            counts = conn.fetch("""
                SELECT 'MOVIES' as table_name, COUNT(*) as count FROM MOVIES
                UNION ALL SELECT 'USERS', COUNT(*) FROM USERS
                UNION ALL SELECT 'VIEWING_EVENTS', COUNT(*) FROM VIEWING_EVENTS
            """)
            
            for row in counts:
                logger.info(f"{row[0]}: {row[1]:,} rows")
            
            # Sample data check
            logger.info("\n📊 Sample Movie Titles:")
            sample_movies = conn.fetch("SELECT title, genre, content_type FROM MOVIES LIMIT 10")
            for row in sample_movies:
                logger.info(f"   {row[0]} ({row[1]}, {row[2]})")
            
            logger.info("\n📊 Sample Users:")
            sample_users = conn.fetch("SELECT username, country, subscription_tier FROM USERS LIMIT 5")
            for row in sample_users:
                logger.info(f"   {row[0]} from {row[1]} ({row[2]} tier)")
            
            # Analytics verification
            logger.info("\n📊 Top 5 Genres by Views:")
            genre_stats = conn.fetch("""
                SELECT m.genre, COUNT(*) as views, AVG(ve.watch_duration_minutes) as avg_duration
                FROM VIEWING_EVENTS ve
                JOIN MOVIES m ON ve.movie_id = m.movie_id
                GROUP BY m.genre
                ORDER BY views DESC
                LIMIT 5
            """)
            for row in genre_stats:
                logger.info(f"   {row[0]}: {row[1]:,} views, avg {row[2]:.1f} min")
            
            logger.info("\n📊 Top 5 Countries by Activity:")
            country_stats = conn.fetch("""
                SELECT u.country, COUNT(DISTINCT ve.user_id) as users, COUNT(*) as views
                FROM VIEWING_EVENTS ve
                JOIN USERS u ON ve.user_id = u.user_id
                GROUP BY u.country
                ORDER BY views DESC
                LIMIT 5
            """)
            for row in country_stats:
                logger.info(f"   {row[0]}: {row[1]} users, {row[2]:,} views")
            
            logger.info("\n📊 Viewing Patterns:")
            pattern_stats = conn.fetch("""
                SELECT 
                    COUNT(DISTINCT user_id) as unique_viewers,
                    AVG(watch_duration_minutes) as avg_watch_time,
                    SUM(CASE WHEN completed THEN 1 ELSE 0 END) * 100.0 / COUNT(*) as completion_rate,
                    COUNT(CASE WHEN watch_duration_minutes >= 120 THEN 1 END) as binge_sessions
                FROM VIEWING_EVENTS
            """)
            row = pattern_stats[0]
            logger.info(f"   Unique viewers: {row[0]:,}")
            logger.info(f"   Avg watch time: {row[1]:.1f} minutes")
            logger.info(f"   Completion rate: {row[2]:.1f}%")
            logger.info(f"   Binge sessions (2+ hrs): {row[3]:,}")
            
            logger.info("="*60)
            
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Error: {e}")
            raise
    
    def generate_all(self):
        """Generate all data"""
        logger.info("🎬 Netflix-like Streaming Platform - Realistic Data Generation")
        logger.info("="*60)
        
        # Generate base data
        movies_df = self.generate_movies()
        users_df = self.generate_users()
        
        # Load to Snowflake (this will also generate events with real IDs)
        self.load_to_snowflake(movies_df, users_df, None)
        
        logger.info("\n✅ Realistic data generation complete!")
        logger.info("\n🚀 Next steps:")
        logger.info("   1. Test locally: cd netflix_dashboard && streamlit run streamlit_app.py")
        logger.info("   2. Deploy to Snowflake: cd netflix_dashboard && snow streamlit deploy --replace")

def main():
    generator = StreamingPlatformDataGenerator(
        num_movies=1000,
        num_users=500,
        num_events=10000
    )
    generator.generate_all()

if __name__ == "__main__":
    main()

