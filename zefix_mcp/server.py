#!/usr/bin/env python3
"""
Zefix MCP Server

A Model Context Protocol server for fetching Swiss company data from zefix.admin.ch.
Provides tools to search for companies and retrieve detailed company information.
"""

import asyncio
import json
import logging
import os
from typing import Any, Sequence
import httpx
from mcp.server.models import InitializationOptions
import mcp.types as types
from mcp.server import NotificationOptions, Server
import mcp.server.stdio
from pydantic import AnyUrl

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("zefix-mcp")

# Zefix API configuration
ZEFIX_BASE_URL = "https://www.zefix.admin.ch/ZefixPublicREST/api/v1"
ZEFIX_TEST_URL = "https://www.zefixintg.admin.ch/ZefixPublicREST/api/v1"

class ZefixClient:
    """Client for interacting with the Zefix API."""
    
    def __init__(self, base_url: str = ZEFIX_BASE_URL, username: str = None, password: str = None, credentials: str = None):
        self.base_url = base_url
        self.username = username
        self.password = password
        self.credentials = credentials  # For backward compatibility
        self.session = None
    
    async def __aenter__(self):
        headers = {}
        auth = None
        
        # Use basic HTTP auth if username/password provided
        if self.username and self.password:
            auth = (self.username, self.password)
        # Fallback to Zefix-Credentials header for backward compatibility
        elif self.credentials:
            headers["Zefix-Credentials"] = self.credentials
        
        self.session = httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            auth=auth,
            timeout=30.0
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()
    
    async def search_companies(self, name: str = None, legal_form: str = None, 
                             registry: str = None, commune: str = None, 
                             max_entries: int = 50) -> dict:
        """Search for companies by various criteria."""
        search_params = {
            "maxEntries": max_entries
        }
        
        if name:
            search_params["name"] = name
        if legal_form:
            search_params["legalForm"] = legal_form
        if registry:
            search_params["registryOfCommerce"] = registry
        if commune:
            search_params["commune"] = commune
        
        response = await self.session.post("/company/search", json=search_params)
        response.raise_for_status()
        return response.json()
    
    async def get_company_by_uid(self, uid: str) -> dict:
        """Get detailed company information by UID."""
        uid_normalized = uid.replace("CHE-", "CHE").replace(".", "")
        response = await self.session.get(f"/company/uid/{uid_normalized}")
        response.raise_for_status()
        return response.json()
    
    async def get_company_by_ehra_id(self, ehra_id: str) -> dict:
        """Get detailed company information by EHRA ID."""
        response = await self.session.get(f"/company/ehra/{ehra_id}")
        response.raise_for_status()
        return response.json()
    
    async def get_registries(self) -> dict:
        """Get list of available registries of commerce."""
        response = await self.session.get("/registry")
        response.raise_for_status()
        return response.json()
    
    async def get_legal_forms(self) -> dict:
        """Get list of available legal forms."""
        response = await self.session.get("/legalform")
        response.raise_for_status()
        return response.json()
    
    async def get_communes(self) -> dict:
        """Get list of political communes."""
        response = await self.session.get("/commune")
        response.raise_for_status()
        return response.json()
    
    async def get_sogc_publication(self, publication_id: str) -> dict:
        """Get SOGC publication by publication number."""
        response = await self.session.get(f"/sogc/{publication_id}")
        response.raise_for_status()
        return response.json()
    
    async def get_sogc_publications_by_date(self, date: str) -> dict:
        """Get SOGC publications by date (YYYY-MM-DD format)."""
        response = await self.session.get(f"/sogc/bydate/{date}")
        response.raise_for_status()
        return response.json()
    
    async def search_companies_advanced(self, name: str = None, legal_form: str = None,
                                      registry: str = None, commune: str = None,
                                      canton: str = None, location: str = None,
                                      status: str = None, max_entries: int = 50) -> dict:
        """Advanced company search with additional location and status filters."""
        search_params = {
            "maxEntries": max_entries
        }
        
        if name:
            search_params["name"] = name
        if legal_form:
            search_params["legalForm"] = legal_form
        if registry:
            search_params["registryOfCommerce"] = registry
        if commune:
            search_params["commune"] = commune
        if canton:
            search_params["canton"] = canton
        if location:
            search_params["domicile"] = location
        if status:
            search_params["status"] = status
        
        response = await self.session.post("/company/search", json=search_params)
        response.raise_for_status()
        return response.json()

# Initialize the MCP server
server = Server("zefix-mcp")

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    """List available tools."""
    return [
        types.Tool(
            name="search_companies",
            description="Search for Swiss companies in the Zefix database by name, legal form, registry, commune, canton, or location",
            inputSchema={
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Company name to search for (partial matches allowed)"
                    },
                    "legal_form": {
                        "type": "string", 
                        "description": "Legal form filter (e.g., 'AG', 'GmbH', 'SA', 'Stiftung')"
                    },
                    "registry": {
                        "type": "string",
                        "description": "Registry of commerce to search in"
                    },
                    "commune": {
                        "type": "string",
                        "description": "Political commune to filter by"
                    },
                    "canton": {
                        "type": "string",
                        "description": "Canton to filter by (e.g., 'ZH', 'BE', 'GE')"
                    },
                    "location": {
                        "type": "string",
                        "description": "Domicile/location to filter by"
                    },
                    "status": {
                        "type": "string",
                        "description": "Company status filter (e.g., 'active', 'inactive')"
                    },
                    "max_entries": {
                        "type": "integer",
                        "description": "Maximum number of entries to return (default: 50)",
                        "minimum": 1,
                        "maximum": 100
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="get_company_details",
            description="Get detailed information about a specific company by UID or EHRA ID",
            inputSchema={
                "type": "object",
                "properties": {
                    "uid": {
                        "type": "string",
                        "description": "Company UID (Unique Identifier)"
                    },
                    "ehra_id": {
                        "type": "string", 
                        "description": "Company EHRA ID (Internal federal registry ID)"
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="get_reference_data",
            description="Get reference data like legal forms, registries, or communes",
            inputSchema={
                "type": "object",
                "properties": {
                    "data_type": {
                        "type": "string",
                        "enum": ["legal_forms", "registries", "communes"],
                        "description": "Type of reference data to retrieve"
                    }
                },
                "required": ["data_type"]
            }
        ),
        types.Tool(
            name="search_sogc_publications",
            description="Search Swiss Official Gazette of Commerce (SOGC) publications by ID or date",
            inputSchema={
                "type": "object",
                "properties": {
                    "publication_id": {
                        "type": "string",
                        "description": "Specific SOGC publication number to retrieve"
                    },
                    "date": {
                        "type": "string",
                        "pattern": "^\\d{4}-\\d{2}-\\d{2}$",
                        "description": "Date to search publications for (YYYY-MM-DD format)"
                    }
                },
                "required": []
            }
        ),
        types.Tool(
            name="search_by_legal_form",
            description="Search companies by specific legal form with detailed filtering",
            inputSchema={
                "type": "object",
                "properties": {
                    "legal_form": {
                        "type": "string",
                        "description": "Legal form to search for (AG, GmbH, SA, Stiftung, Verein, etc.)"
                    },
                    "location": {
                        "type": "string",
                        "description": "Optional location filter"
                    },
                    "canton": {
                        "type": "string",
                        "description": "Optional canton filter"
                    },
                    "max_entries": {
                        "type": "integer",
                        "description": "Maximum number of entries to return (default: 50)",
                        "minimum": 1,
                        "maximum": 100
                    }
                },
                "required": ["legal_form"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(
    name: str, arguments: dict | None
) -> list[types.TextContent]:
    """Handle tool calls."""
    
    if arguments is None:
        arguments = {}
    
    # Get credentials from environment
    username = os.getenv("ZEFIX_USERNAME")
    password = os.getenv("ZEFIX_PASSWORD")
    credentials = os.getenv("ZEFIX_CREDENTIALS")  # Fallback for backward compatibility
    
    try:
        async with ZefixClient(username=username, password=password, credentials=credentials) as client:
            
            if name == "search_companies":
                result = await client.search_companies_advanced(
                    name=arguments.get("name"),
                    legal_form=arguments.get("legal_form"),
                    registry=arguments.get("registry"),
                    commune=arguments.get("commune"),
                    canton=arguments.get("canton"),
                    location=arguments.get("location"),
                    status=arguments.get("status"),
                    max_entries=arguments.get("max_entries", 50)
                )
                
                companies = result if isinstance(result, list) else result.get('companies', result)
                return [types.TextContent(
                    type="text",
                    text=f"Found {len(companies)} companies:\n\n" +
                         json.dumps(companies, indent=2, ensure_ascii=False)
                )]

            elif name == "search_by_legal_form":
                result = await client.search_companies_advanced(
                    legal_form=arguments["legal_form"],
                    location=arguments.get("location"),
                    canton=arguments.get("canton"),
                    max_entries=arguments.get("max_entries", 50)
                )

                companies = result if isinstance(result, list) else result.get('companies', result)
                return [types.TextContent(
                    type="text",
                    text=f"Found {len(companies)} companies with legal form '{arguments['legal_form']}':\n\n" +
                         json.dumps(companies, indent=2, ensure_ascii=False)
                )]
                
            elif name == "search_sogc_publications":
                if "publication_id" in arguments:
                    result = await client.get_sogc_publication(arguments["publication_id"])
                    return [types.TextContent(
                        type="text",
                        text=f"SOGC Publication {arguments['publication_id']}:\n\n" +
                             json.dumps(result, indent=2, ensure_ascii=False)
                    )]
                elif "date" in arguments:
                    result = await client.get_sogc_publications_by_date(arguments["date"])
                    publications = result.get('publications', [])
                    return [types.TextContent(
                        type="text",
                        text=f"Found {len(publications)} SOGC publications for {arguments['date']}:\n\n" +
                             json.dumps(result, indent=2, ensure_ascii=False)
                    )]
                else:
                    return [types.TextContent(
                        type="text",
                        text="Error: Either 'publication_id' or 'date' must be provided"
                    )]
            
            elif name == "get_company_details":
                if "uid" in arguments:
                    result = await client.get_company_by_uid(arguments["uid"])
                elif "ehra_id" in arguments:
                    result = await client.get_company_by_ehra_id(arguments["ehra_id"])
                else:
                    return [types.TextContent(
                        type="text",
                        text="Error: Either 'uid' or 'ehra_id' must be provided"
                    )]
                
                return [types.TextContent(
                    type="text", 
                    text=f"Company details:\n\n" + 
                         json.dumps(result, indent=2, ensure_ascii=False)
                )]
                
            elif name == "get_reference_data":
                data_type = arguments["data_type"]
                
                if data_type == "legal_forms":
                    result = await client.get_legal_forms()
                elif data_type == "registries":
                    result = await client.get_registries()
                elif data_type == "communes":
                    result = await client.get_communes()
                else:
                    return [types.TextContent(
                        type="text",
                        text=f"Error: Unknown data type '{data_type}'"
                    )]
                
                return [types.TextContent(
                    type="text",
                    text=f"{data_type.replace('_', ' ').title()}:\n\n" +
                         json.dumps(result, indent=2, ensure_ascii=False)
                )]
            
            else:
                return [types.TextContent(
                    type="text",
                    text=f"Error: Unknown tool '{name}'"
                )]
                
    except httpx.HTTPStatusError as e:
        return [types.TextContent(
            type="text",
            text=f"HTTP Error {e.response.status_code}: {e.response.text}"
        )]
    except Exception as e:
        logger.exception(f"Error calling tool {name}")
        return [types.TextContent(
            type="text", 
            text=f"Error: {str(e)}"
        )] 

async def main():
    """Main entry point for the server."""
    # Run the server using stdin/stdout streams
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="zefix-mcp",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())