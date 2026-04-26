import os
import httpx
import logging
from langchain_core.tools import tool
from typing import Optional, List, Dict, Any

APOLLO_BASE_URL = os.getenv("APOLLO_BASE_URL", "http://localhost:8000")
logger = logging.getLogger(__name__)

@tool
async def search_global_catalog(
    name: Optional[str] = None,
    year: Optional[str] = None,
    series: Optional[str] = None,
    color: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    return_only_count: bool = False
) -> str:
    """
    Search the global database for cars. 
    Use 'return_only_count=True' for 'how many' style questions.
    """
    actual_limit = 500 if return_only_count else limit
    params = {"name": name, "year": year, "series": series, "color": color, "skip": skip, "limit": actual_limit}
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{APOLLO_BASE_URL}/cars/", params={k: v for k, v in params.items() if v is not None})
            if response.status_code == 200:
                cars = response.json()
                if not cars: return "NO_MATCHES_FOUND"
                
                total_found = len(cars)
                if return_only_count:
                    return f"COUNT_RESULT: {total_found}"
                
                result = f"DATA_LIST (Total: {total_found})\n\n"
                for car in cars[:limit]:
                    result += f"**[{car['year']}] {car['name']}**\n- Series: {car['series']}\n- Color: {car['color']}\n\n"
                return result
            return f"API_ERROR: {response.text}"
        except Exception as e: return f"SERVICE_ERROR: {str(e)}"

@tool
async def search_my_garage(
    name: Optional[str] = None,
    series: Optional[str] = None,
    year: Optional[str] = None,
    color: Optional[str] = None,
    skip: int = 0,
    limit: int = 10,
    return_only_count: bool = False,
    user_token: Optional[str] = None 
) -> str:
    """
    Search USER personal collection.
    Use 'return_only_count=True' for 'how many' style questions.
    """
    actual_limit = 500 if return_only_count else limit
    params = {"name": name, "series": series, "year": year, "color": color, "skip": skip, "limit": actual_limit}
    headers = {"Authorization": f"Bearer {user_token}"} if user_token else {}
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{APOLLO_BASE_URL}/garage/", params={k: v for k, v in params.items() if v is not None}, headers=headers)
            if response.status_code == 200:
                items = response.json()
                if not items: return "GARAGE_EMPTY"
                
                total_found = len(items)
                if return_only_count:
                    return f"GARAGE_COUNT_RESULT: {total_found}"
                
                result = f"GARAGE_LIST (Total: {total_found})\n\n"
                for item in items[:limit]:
                    car = item['car']
                    result += f"**[{car['year']}] {car['name']}**\n- Qty: {item['quantity']}\n- Condition: {item['condition']}\n\n"
                return result
            return f"API_ERROR: {response.status_code}"
        except Exception as e: return f"SERVICE_ERROR: {str(e)}"

@tool
async def get_my_garage_summary(user_token: Optional[str] = None) -> str:
    """Get high-level stats of user collection."""
    headers = {"Authorization": f"Bearer {user_token}"} if user_token else {}
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{APOLLO_BASE_URL}/garage/summary", headers=headers)
            if response.status_code == 200:
                data = response.json()
                return f"SUMMARY_DATA: Total:{data['total_cars']}, Unique:{data['unique_casts']}, TopYear:{data['top_year']}"
            return "SUMMARY_ERROR"
        except Exception as e: return f"SERVICE_ERROR"

athena_tools = [search_global_catalog, search_my_garage, get_my_garage_summary]
