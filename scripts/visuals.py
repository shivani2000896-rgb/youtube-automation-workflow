#!/usr/bin/env python3
"""Visuals Fetcher Module - Pixabay"""

import os
import json
import time
import requests
from pathlib import Path
from typing import List, Dict
from dotenv import load_dotenv

load_dotenv()


class VisualsFetcher:
    def __init__(self):
        self.api_key = os.getenv('PIXABAY_API_KEY')
        if not self.api_key:
            raise ValueError("PIXABAY_API_KEY not found in environment variables.")
        self.output_dir = os.getenv('OUTPUT_DIR', 'output')
        self.video_search_url = "https://pixabay.com/api/videos/"

    def search_videos(self, query: str, count: int = 5,
                      orientation: str = "landscape",
                      size: str = "medium") -> List[Dict]:
        print(f"🔍 Searching Pixabay for videos: '{query}'")
        params = {
            "key": self.api_key,
            "q": query[:100],
            "per_page": max(3, min(count * 3, 50)),
            "safesearch": "true",
        }
        try:
            response = requests.get(self.video_search_url, params=params, timeout=30)
            response.raise_for_status()
            hits = response.json().get('hits', [])
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Failed to fetch videos from Pixabay: {str(e)}")

        if not hits:
            print(f"⚠️  No videos found for query: '{query}'")
            return []

        order = ['large', 'medium', 'small'] if size == 'large' else ['medium', 'large', 'small']
        results = []
        for v in hits:
            files = v.get('videos', {})
            for key in order:
                f = files.get(key)
                if f and f.get('url'):
                    results.append({
                        "id": v['id'],
                        "url": f['url'],
                        "width": f.get('width', 1920),
                        "height": f.get('height', 1080),
                        "duration": v.get('duration', 0),
                        "query": query,
                    })
                    break
            if len(results) >= count:
                break

        print(f"✅ Found {len(results)} videos")
        return results

    def download_video(self, url: str, filename: str, subfolder: str = "clips") -> str:
        output_path = Path(self.output_dir) / subfolder
        output_path.mkdir(parents=True, exist_ok=True)
        filepath = output_path / filename
        print(f"⬇️  Downloading: {filename}")
        try:
            response = requests.get(url, stream=True, timeout=60)
            response.raise_for_status()
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
            print(f"✅ Downloaded: {filepath}")
            return str(filepath)
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"Failed to download video: {str(e)}")

    def fetch_videos_for_script(self, script_data: Dict = None) -> List[str]:
        if script_data is None:
            script_path = f"{self.output_dir}/script.json"
            try:
                with open(script_path, 'r') as f:
                    script_data = json.load(f)
            except FileNotFoundError:
                raise FileNotFoundError(f"Script file not found: {script_path}")

        try:
            with open('config/topics.json', 'r') as f:
                topics_data = json.load(f)
            script_topic = script_data.get('topic', '')
            visual_queries = []
            for topic in topics_data.get('topics', []):
                if topic['title'].lower() in script_topic.lower():
                    visual_queries = topic.get('visual_queries', [])
                    break
            if not visual_queries:
                visual_queries = script_data.get('tags', ['technology'])[:3]
        except Exception:
            visual_queries = ['technology', 'abstract', 'business']

        print(f"\n📹 Fetching videos for queries: {visual_queries}")
        downloaded_files = []
        videos_per_query = 2

        for idx, query in enumerate(visual_queries):
            videos = self.search_videos(query, count=videos_per_query)
            for vid_idx, video in enumerate(videos):
                filename = f"clip_{idx}_{vid_idx}.mp4"
                try:
                    downloaded_files.append(self.download_video(video['url'], filename))
                    time.sleep(1)
                except Exception as e:
                    print(f"⚠️  Failed to download {filename}: {str(e)}")

        metadata = {
            "downloaded_files": downloaded_files,
            "queries": visual_queries,
            "total_clips": len(downloaded_files),
        }
        with open(f'{self.output_dir}/visuals_metadata.json', 'w') as f:
            json.dump(metadata, f, indent=2)

        print(f"\n✅ Downloaded {len(downloaded_files)} video clips")
        return downloaded_files


def main():
    try:
        fetcher = VisualsFetcher()
        output_dir = os.getenv('OUTPUT_DIR', 'output')
        if os.path.exists(f"{output_dir}/script.json"):
            fetcher.fetch_videos_for_script()
        else:
            for query in ["technology", "nature", "city"]:
                for idx, video in enumerate(fetcher.search_videos(query, count=2)):
                    fetcher.download_video(video['url'], f"sample_{query}_{idx}.mp4")
                    time.sleep(1)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        raise


if __name__ == "__main__":
    main()
