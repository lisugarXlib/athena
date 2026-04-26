import httpx
import logging
from langchain_core.tools import tool
from typing import Optional, List, Dict, Any
from config import settings 

logger = logging.getLogger(__name__)

@tool
async def query_global_catalog(
    name: Optional[str] = None,
    year: Optional[str] = None,
    series: Optional[str] = None,
    color: Optional[str] = None,
    skip: int = 0,
    limit: Optional[int] = None,
    return_only_count: bool = False
) -> str:
    """Query global Hot Wheels database for vehicle information."""
    actual_limit_val = limit if limit is not None else settings.pagination_default_limit
    fetch_limit = settings.pagination_max_count_fetch if return_only_count else actual_limit_val
    params = {"name": name, "year": year, "series": series, "color": color, "skip": skip, "limit": fetch_limit}
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{settings.apollo_base_url}/cars/", params={k: v for k, v in params.items() if v is not None})
            if response.status_code == 200:
                data = response.json()
                if not data: return "STATUS: NO_DATA"
                if return_only_count: return f"DATA_COUNT: {len(data)}"
                
                res = f"DATA_LIST (Total: {len(data)})\n\n"
                for item in data[:actual_limit_val]:
                    label = f"**[{item['year']}] {item['name']}**"
                    full_link = f"[{label}](/admin/models/{item.get('model_id')})"
                    res += f"- {full_link}\n  Series: {item['series']}\n\n"
                return res
            return "STATUS: ERROR"
        except Exception: return "STATUS: OFFLINE"

@tool
async def query_personal_subset(
    name: Optional[str] = None,
    series: Optional[str] = None,
    year: Optional[str] = None,
    color: Optional[str] = None,
    skip: int = 0,
    limit: Optional[int] = None,
    return_only_count: bool = False,
    user_token: Optional[str] = None
) -> str:
    """Query the user's personal garage inventory. Requires user_token."""
    if not user_token:
        return "STATUS: UNAUTHORIZED (Missing Token)"
        
    actual_limit_val = limit if limit is not None else settings.pagination_default_limit
    fetch_limit = settings.pagination_max_count_fetch if return_only_count else actual_limit_val
    params = {"name": name, "series": series, "year": year, "color": color, "skip": skip, "limit": fetch_limit}
    headers = {"Authorization": f"Bearer {user_token}"}
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{settings.apollo_base_url}/garage/", params={k: v for k, v in params.items() if v is not None}, headers=headers)
            if response.status_code == 200:
                data = response.json()
                if not data: return "STATUS: EMPTY"
                if return_only_count: return f"DATA_COUNT: {len(data)}"
                
                res = f"INVENTORY_LIST\n\n"
                for entry in data[:actual_limit_val]:
                    car = entry['car']
                    label = f"**[{car['year']}] {car['name']}**"
                    full_link = f"[{label}](/garage/{entry['id']})"
                    res += f"- {full_link}\n  Info: Qty {entry['quantity']} | {entry['condition']}\n\n"
                return res
            return f"STATUS: UNAUTHORIZED ({response.status_code})"
        except Exception as e: return f"STATUS: ERROR ({str(e)})"

@tool
async def get_inventory_overview(user_token: Optional[str] = None) -> str:
    """Get high-level summary of user's personal garage. Requires user_token."""
    if not user_token:
        return "STATUS: UNAUTHORIZED (Missing Token)"

    headers = {"Authorization": f"Bearer {user_token}"}
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{settings.apollo_base_url}/garage/summary", headers=headers)
            if response.status_code == 200:
                d = response.json()
                return f"OVERVIEW: Total:{d['total_cars']}, Unique:{d['unique_casts']}"
            return f"TOOL_ERROR: HTTP_{response.status_code} from Apollo"
        except Exception as e: return f"TOOL_ERROR: Connection failed to {settings.apollo_base_url} ({str(e)})"

athena_tools = [query_global_catalog, query_personal_subset, get_inventory_overview]
