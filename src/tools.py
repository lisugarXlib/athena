import httpx
import logging
from langchain_core.tools import tool
from typing import Optional, List, Dict, Any
from config import settings 

logger = logging.getLogger(__name__)

@tool
async def search_global_catalog(
    name: Optional[str] = None,
    year: Optional[str] = None,
    series: Optional[str] = None,
    color: Optional[str] = None,
    skip: int = 0,
    limit: Optional[int] = None,
    return_only_count: bool = False,
    **kwargs # Catch-all for extra arguments like user_token
) -> str:
    """
    Search the global Hot Wheels database. 
    Set 'return_only_count=True' if the user only asks for the TOTAL NUMBER of cars.
    """
    # Use settings if no limit provided
    actual_limit_val = limit if limit is not None else settings.pagination_default_limit
    fetch_limit = settings.pagination_max_count_fetch if return_only_count else actual_limit_val
    
    params = {"name": name, "year": year, "series": series, "color": color, "skip": skip, "limit": fetch_limit}
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{settings.apollo_base_url}/cars/", 
                params={k: v for k, v in params.items() if v is not None}
            )
            if response.status_code == 200:
                cars = response.json()
                if not cars: return "NO_MATCHES_FOUND"
                
                total_found = len(cars)
                if return_only_count:
                    return f"COUNT_RESULT: {total_found}"
                
                result = f"### SEARCH_RESULTS ({total_found} total, page {skip//actual_limit_val + 1})\n\n"
                for car in cars[:actual_limit_val]:
                    result += f"**[{car['year']}] {car['name']}**\n"
                    result += f"- 🔗 ModelLinkID: {car.get('model_id')}\n"
                    result += f"- Series: {car['series']}\n"
                    result += f"- Color: {car['color']}\n\n"
                
                if total_found > actual_limit_val:
                    result += f"---\n*NOTE: Only showing {actual_limit_val} items. Ask for 'next page' (skip={skip+actual_limit_val}) to see more.*"
                elif total_found == actual_limit_val:
                    result += f"---\n*NOTE: Only showing {actual_limit_val} items. There might be more on the next page.*"
                
                return result
            else: return f"ERROR_API: {response.text}"
        except Exception as e: return f"ERROR_SERVICE: {str(e)}"

@tool
async def search_my_garage(
    name: Optional[str] = None,
    series: Optional[str] = None,
    year: Optional[str] = None,
    color: Optional[str] = None,
    skip: int = 0,
    limit: Optional[int] = None,
    return_only_count: bool = False,
    user_token: Optional[str] = None 
) -> str:
    """
    Search USER personal collection.
    Use 'return_only_count=True' for 'how many' style questions.
    """
    actual_limit_val = limit if limit is not None else settings.pagination_default_limit
    fetch_limit = settings.pagination_max_count_fetch if return_only_count else actual_limit_val
    
    params = {"name": name, "series": series, "year": year, "color": color, "skip": skip, "limit": fetch_limit}
    headers = {"Authorization": f"Bearer {user_token}"} if user_token else {}
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{settings.apollo_base_url}/garage/", 
                params={k: v for k, v in params.items() if v is not None}, 
                headers=headers
            )
            if response.status_code == 200:
                items = response.json()
                if not items: return "GARAGE_EMPTY"
                
                total_found = len(items)
                if return_only_count:
                    return f"GARAGE_COUNT_RESULT: {total_found}"
                
                result = f"### GARAGE_RESULTS ({total_found} total)\n\n"
                for item in items[:actual_limit_val]:
                    car = item['car']
                    result += f"**[{car['year']}] {car['name']}**\n"
                    result += f"- 🔗 LinkID: {item['id']}\n"
                    result += f"- Qty: {item['quantity']} | Condition: {item['condition']}\n"
                    result += f"- Color: {car.get('color', 'N/A')}\n\n"

                if total_found > actual_limit_val:
                    result += f"---\n*NOTE: Showing {actual_limit_val} of {total_found} items.*"
                
                return result
            elif response.status_code == 401: return "ERROR_AUTH: Authentication failed."
            else: return f"ERROR_API: {response.status_code}"
        except Exception as e: return f"ERROR_SERVICE: {str(e)}"

@tool
async def get_my_garage_summary(user_token: Optional[str] = None) -> str:
    """Get high-level stats of user collection."""
    headers = {"Authorization": f"Bearer {user_token}"} if user_token else {}
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{settings.apollo_base_url}/garage/summary", headers=headers)
            if response.status_code == 200:
                data = response.json()
                return f"SUMMARY_DATA: Total:{data['total_cars']}, Unique:{data['unique_casts']}, TopYear:{data['top_year']}"
            return "SUMMARY_ERROR"
        except Exception as e: return f"SERVICE_ERROR"

athena_tools = [search_global_catalog, search_my_garage, get_my_garage_summary]
