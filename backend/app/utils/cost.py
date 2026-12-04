"""
Cost calculation utilities for trip budget estimation.
Imports the main calculate_cost function from distance.py to avoid duplication.
"""

from app.utils.distance import calculate_cost

# Re-export for backward compatibility
__all__ = ["calculate_cost"]