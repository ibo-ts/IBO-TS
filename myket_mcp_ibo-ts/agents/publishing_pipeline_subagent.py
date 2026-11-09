import logging
from typing import Dict, Any, Optional
try:
    from ..tools.api_client import MyketAPIClient
except (ImportError, ValueError):
    from tools.api_client import MyketAPIClient

logger = logging.getLogger("PublishingPipelineSubAgent")


class PublishingPipelineSubAgent:
    """Sub-Agent responsible for orchestrating official releases, in-app products,

    and verify tokens via Myket Developer REST API.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.client = MyketAPIClient(api_key=api_key)

    async def get_store_status(self, token: Optional[str] = None) -> Dict[str, Any]:
        """Queries application status and in-app catalog on Myket."""
        app_info = await self.client.get_application_info(token)
        products = await self.client.list_products(token)

        return {
            "status": "success",
            "app_info": app_info,
            "in_app_products": products,
        }

    async def verify_purchase_flow(self, sku: str, purchase_token: str, token: Optional[str] = None) -> Dict[str, Any]:
        """Validates a purchase token against Myket."""
        return await self.client.verify_purchase(sku, purchase_token, token)
