"""
IBO-TS Myket Specialized Model Context Protocol (MCP) Server
============================================================
Provides autonomous governance, reviewer notification auditing, code remediation,
and API-level integration for the Myket Android app store.
"""

import sys
import json
import logging
import asyncio
from typing import Dict, Any, List

from config import get_active_ai_key, get_mcp_state, save_mcp_state
from tools.code_auditor import MyketCodeAuditor
from tools.code_remediator import MyketCodeRemediator
from tools.web_scraper import MyketScraper
from tools.api_client import MyketAPIClient
from agents.myket_master_agent import MyketMasterAgent
from deepgraph.registry import deepgraph_node

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("MyketMCPServer")

# List of Tools Exposed via MCP
MCP_TOOLS: List[Dict[str, Any]] = [
    {
        "name": "myket_audit_android",
        "description": "Performs comprehensive compliance audit of AndroidManifest.xml, build.gradle, AIDL billing, and financial risk disclaimers against 100% of Myket rules.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "verbose": {"type": "boolean", "default": True, "description": "Include line-by-line inspection details"}
            }
        }
    },
    {
        "name": "myket_auto_remediate",
        "description": "Applies surgical, standard-compliant code and configuration patches to AndroidManifest, build.gradle, and resources to fix Myket review rejections and policy defects.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "component": {
                    "type": "string",
                    "enum": ["all", "manifest", "gradle", "disclaimers"],
                    "default": "all",
                    "description": "Specific component to remediate"
                }
            }
        }
    },
    {
        "name": "myket_notifications_fetch",
        "description": "Fetches and analyzes notification bell alerts, expert reviewer rejections, and developer tickets from the Myket Developer Console.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "session_cookie": {
                    "type": "string",
                    "description": "Optional developer portal session cookie for authenticated live scraping"
                }
            }
        }
    },
    {
        "name": "myket_record_review_comment",
        "description": "Ingests reviewer rejection comments or change requests directly, categorizing the defects for automated remediation.",
        "inputSchema": {
            "type": "object",
            "required": ["title", "comments"],
            "properties": {
                "title": {"type": "string", "description": "Subject or title of the review comment"},
                "comments": {"type": "string", "description": "Full rejection message or defect details provided by Myket reviewers"}
            }
        }
    },
    {
        "name": "myket_scrape_rules",
        "description": "Scrapes and syncs latest regulations, targetSdk requirements, and SDK updates from developer.myket.ir and github.com/myketstore.",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    },
    {
        "name": "myket_api_query",
        "description": "Executes authorized REST operations against Myket Developer Partner API using the full-allow X-Access-Token (e.g., verify purchase, list products, consume token, get app info).",
        "inputSchema": {
            "type": "object",
            "required": ["action"],
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["get_application_info", "list_products", "verify_purchase", "consume_purchase", "start_web_iap", "verify_rsa_signature"],
                    "description": "API action to perform"
                },
                "api_key": {"type": "string", "description": "Optional X-Access-Token override"},
                "sku": {"type": "string", "description": "Product SKU ID for purchase verification / consumption"},
                "purchase_token": {"type": "string", "description": "Purchase token to verify or consume"},
                "callback_url": {"type": "string", "description": "Callback URL for Web IAP"},
                "signed_data": {"type": "string", "description": "INAPP_PURCHASE_DATA string to verify against RSA signature"},
                "signature": {"type": "string", "description": "INAPP_DATA_SIGNATURE base64 string"}
            }
        }
    },
    {
        "name": "myket_full_lifecycle_review",
        "description": "Master orchestrator pipeline: Checks notifications, scrapes latest guidelines, runs deep audit, executes surgical fixes, and verifies 100% store readiness.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "auto_fix": {"type": "boolean", "default": True, "description": "Whether to automatically apply standard fixes if violations are detected"}
            }
        }
    },
    {
        "name": "deepgraph_sync_node",
        "description": "Returns DeepGraph node registry status, inter-MCP endpoints, and metadata for multi-MCP orchestration.",
        "inputSchema": {
            "type": "object",
            "properties": {}
        }
    }
]


class MyketMCPServer:
    """Async stdio-based MCP Server."""

    def __init__(self):
        self.auditor = MyketCodeAuditor()
        self.remediator = MyketCodeRemediator()
        self.scraper = MyketScraper()
        self.master_agent = MyketMasterAgent()

    async def handle_tool_call(self, name: str, args: Dict[str, Any]) -> Dict[str, Any]:
        logger.info(f"Executing tool: {name} with args: {args}")

        if name == "myket_audit_android":
            return self.auditor.audit_all()

        elif name == "myket_auto_remediate":
            component = args.get("component", "all")
            if component == "manifest":
                return self.remediator.remediate_manifest()
            elif component == "gradle":
                return self.remediator.remediate_gradle()
            elif component == "disclaimers":
                return self.remediator.remediate_disclaimers()
            else:
                return self.remediator.apply_standard_myket_fixes()

        elif name == "myket_notifications_fetch":
            cookie = args.get("session_cookie")
            notifications = await self.scraper.fetch_header_notifications(cookie)
            return {
                "status": "success",
                "count": len(notifications),
                "notifications": notifications
            }

        elif name == "myket_record_review_comment":
            title = args.get("title", "Review Objection")
            comments = args.get("comments", "")
            return self.scraper.record_manual_expert_review(title, comments)

        elif name == "myket_scrape_rules":
            return await self.scraper.scrape_guidelines_and_rules()

        elif name == "myket_api_query":
            action = args.get("action")
            client = MyketAPIClient(api_key=args.get("api_key"))
            token = args.get("api_key")

            if action == "get_application_info":
                return await client.get_application_info(token)
            elif action == "list_products":
                return await client.list_products(token)
            elif action == "verify_purchase":
                return await client.verify_purchase(args.get("sku", ""), args.get("purchase_token", ""), token)
            elif action == "consume_purchase":
                return await client.consume_purchase(args.get("sku", ""), args.get("purchase_token", ""), token)
            elif action == "start_web_iap":
                return await client.start_web_iap(args.get("sku", ""), args.get("callback_url", ""), token=token)
            elif action == "verify_rsa_signature":
                return client.verify_rsa_signature(args.get("signed_data", ""), args.get("signature", ""))
            else:
                return {"status": "error", "message": f"Unknown API action: {action}"}

        elif name == "myket_full_lifecycle_review":
            auto_fix = args.get("auto_fix", True)
            return await self.master_agent.execute_full_lifecycle_review(auto_fix=auto_fix)

        elif name == "deepgraph_sync_node":
            return deepgraph_node.get_node_status()

        else:
            return {"status": "error", "message": f"Tool '{name}' not found."}

    async def handle_request(self, req: Dict[str, Any]) -> Dict[str, Any]:
        req_id = req.get("id")
        method = req.get("method")

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "serverInfo": {
                        "name": "myket_mcp_ibo-ts",
                        "version": "1.0.0"
                    },
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                        "prompts": {"listChanged": False}
                    }
                }
            }

        elif method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"tools": MCP_TOOLS}
            }

        elif method == "tools/call":
            params = req.get("params", {})
            tool_name = params.get("name")
            args = params.get("arguments", {})
            try:
                res = await self.handle_tool_call(tool_name, args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}]
                    }
                }
            except Exception as e:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32000, "message": str(e)}
                }

        elif method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}}

    def run(self):
        """Cross-platform synchronous stdio reader loop."""
        for line in sys.stdin:
            raw_text = line.strip()
            if not raw_text:
                continue
            try:
                req = json.loads(raw_text)
                resp = asyncio.run(self.handle_request(req))
                sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
                sys.stdout.flush()
            except Exception as e:
                err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {e}"}}
                sys.stdout.write(json.dumps(err) + "\n")
                sys.stdout.flush()


def main():
    server = MyketMCPServer()
    server.run()


if __name__ == "__main__":
    main()
