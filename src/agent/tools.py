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
    Search the global Hot Wheels database. 
    Set 'return_only_count=True' if the user only asks for the TOTAL NUMBER of cars.
    """
    actual_limit = 500 if return_only_count else limit
    params = {
        "name": name, "year": year, "series": series, "color": color, 
        "skip": skip, "limit": actual_limit
    }
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{APOLLO_BASE_URL}/cars/", params={k: v for k, v in params.items() if v is not None})
            if response.status_code == 200:
                cars = response.json()
                if not cars: return "No matching cars found."

                total_found = len(cars)
                if return_only_count:
                    suffix = "+" if total_found >= actual_limit else ""
                    return f"### 📊 统计结果\n在库中为您找到 **{total_found}{suffix}** 个符合条件的变种。"
                
                # Elegant Card List Format
                result = f"### 🏎️ 发现 {total_found} 款匹配车型 (第 {skip//limit + 1} 页)\n\n"
                for car in cars[:limit]:
                    result += f"**[{car['year']}] {car['name']}**\n"
                    result += f"- 📅 系列: {car['series']}\n"
                    result += f"- 🎨 颜色: {car['color']}\n\n"
                
                if total_found > limit:
                    result += f"---\n*💡 仅显示前 {limit} 项。回复 **'下一页'** 查看更多。*"
                
                return result
            else: return f"❌ 查询失败: {response.text}"
        except Exception as e: return f"💥 服务暂不可用: {str(e)}"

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
    Search YOUR personal collection. 
    Set 'return_only_count=True' if the user only asks for the TOTAL NUMBER of cars you own.
    """
    actual_limit = 500 if return_only_count else limit
    params = {
        "name": name, "series": series, "year": year, "color": color, 
        "skip": skip, "limit": actual_limit
    }
    headers = {"Authorization": f"Bearer {user_token}"} if user_token else {}
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{APOLLO_BASE_URL}/garage/", params={k: v for k, v in params.items() if v is not None}, headers=headers)
            if response.status_code == 200:
                items = response.json()
                if not items: return "您的收藏中没有符合条件的车型。"
                
                total_found = len(items)
                if return_only_count:
                    return f"### 📦 收藏统计\n您的私库中共有 **{total_found}** 款匹配的车型。"
                
                # Card List Format for personal collection
                result = f"### 🏠 您的私库结果 ({total_found} 款)\n\n"
                for item in items[:limit]:
                    car = item['car']
                    result += f"**[{car['year']}] {car['name']}**\n"
                    result += f"- 🔢 数量: `{item['quantity']}` | 💎 品相: *{item['condition']}*\n"
                    result += f"- 🎨 颜色: {car.get('color', 'N/A')}\n\n"
                
                if total_found > limit:
                    result += f"---\n*💡 仅显示前 {limit} 项，建议您进一步筛选。*"
                
                return result
            elif response.status_code == 401: return "身份验证失败，请重新登录。"
            else: return f"❌ 查询失败: {response.text}"
        except Exception as e: return f"💥 服务暂不可用: {str(e)}"

@tool
async def get_my_garage_summary(user_token: Optional[str] = None) -> str:
    """
    Get a statistical summary of your personal collection.
    Authentication is handled automatically.
    """
    headers = {"Authorization": f"Bearer {user_token}"} if user_token else {}
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{APOLLO_BASE_URL}/garage/summary", headers=headers)
            if response.status_code == 200:
                data = response.json()
                res = "### 📊 车库概览\n\n"
                res += f"- 🚗 **总车辆数**: `{data['total_cars']}`\n"
                res += f"- 🔍 **独立型号**: `{data['unique_casts']}`\n"
                res += f"- 🏆 **收藏重心**: `{data['top_year']}` 年款最多\n"
                return res
            else: return "无法获取车库概览，请确认已登录。"
        except Exception as e: return f"💥 服务暂不可用: {str(e)}"

athena_tools = [search_global_catalog, search_my_garage, get_my_garage_summary]
