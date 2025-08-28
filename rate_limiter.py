import time
import threading
from collections import deque
from typing import Optional

class RateLimiter:
    """Rate limiter for OpenAI API calls"""
    
    def __init__(self, max_requests: int = 3, time_window: int = 60):
        """
        Initialize rate limiter
        
        Args:
            max_requests: Maximum requests allowed in time window
            time_window: Time window in seconds (default: 60 seconds = 1 minute)
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.requests = deque()
        self.lock = threading.Lock()
    
    def wait_if_needed(self) -> None:
        """Wait if rate limit would be exceeded"""
        with self.lock:
            now = time.time()
            
            # Remove old requests outside the time window
            while self.requests and now - self.requests[0] > self.time_window:
                self.requests.popleft()
            
            # If we're at the limit, wait until we can make another request
            if len(self.requests) >= self.max_requests:
                wait_time = self.time_window - (now - self.requests[0])
                if wait_time > 0:
                    print(f"Rate limit reached. Waiting {wait_time:.1f} seconds...")
                    time.sleep(wait_time)
                    # Recursive call to check again after waiting
                    self.wait_if_needed()
            
            # Add current request
            self.requests.append(now)
    
    def get_status(self) -> dict:
        """Get current rate limit status"""
        with self.lock:
            now = time.time()
            # Remove old requests
            while self.requests and now - self.requests[0] > self.time_window:
                self.requests.popleft()
            
            return {
                'current_requests': len(self.requests),
                'max_requests': self.max_requests,
                'time_window': self.time_window,
                'remaining_requests': max(0, self.max_requests - len(self.requests))
            }

# Global rate limiter instance
openai_rate_limiter = RateLimiter(max_requests=3, time_window=60)  # 3 requests per minute
