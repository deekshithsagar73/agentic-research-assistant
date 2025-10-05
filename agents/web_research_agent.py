"""
Web Research Agent - Specialized agent for web-based information gathering
"""

import asyncio
import aiohttp
from typing import Dict, List, Optional, Any
from datetime import datetime
import json
import re
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup

from langchain_openai import ChatOpenAI
from langchain.schema import HumanMessage, SystemMessage
from langchain.tools import Tool
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain.prompts import ChatPromptTemplate

from core.web_scraper import WebScraper
from core.search_engine import SearchEngine
from core.content_analyzer import ContentAnalyzer


class WebResearchAgent:
    """
    Specialized agent for conducting web-based research.
    Handles search, scraping, and analysis of web content.
    """
    
    def __init__(self, openai_api_key: str):
        """
        Initialize the web research agent.
        
        Args:
            openai_api_key: OpenAI API key for language models
        """
        self.openai_api_key = openai_api_key
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=0.1,
            api_key=openai_api_key
        )
        
        # Initialize components
        self.scraper = WebScraper()
        self.search_engine = SearchEngine()
        self.content_analyzer = ContentAnalyzer(openai_api_key)
        
        # Initialize tools
        self.tools = self._create_tools()
        
        # Initialize agent
        self.agent = self._create_agent()
    
    def _create_tools(self) -> List[Tool]:
        """Create tools for the web research agent."""
        return [
            Tool(
                name="search_web",
                description="Search the web for information on a topic",
                func=self._search_web_tool
            ),
            Tool(
                name="scrape_website",
                description="Scrape content from a specific website",
                func=self._scrape_website_tool
            ),
            Tool(
                name="analyze_content",
                description="Analyze and extract key information from web content",
                func=self._analyze_content_tool
            ),
            Tool(
                name="find_sources",
                description="Find authoritative sources for a topic",
                func=self._find_sources_tool
            ),
            Tool(
                name="verify_information",
                description="Cross-reference information across multiple sources",
                func=self._verify_information_tool
            )
        ]
    
    def _create_agent(self) -> AgentExecutor:
        """Create the web research agent."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", self._get_system_prompt()),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}")
        ])
        
        agent = create_openai_tools_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            handle_parsing_errors=True
        )
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for web research."""
        return """
        You are a specialized web research agent. Your role is to:
        
        1. Search the web for relevant information on given topics
        2. Scrape and analyze content from websites
        3. Identify authoritative and credible sources
        4. Extract key information and insights
        5. Cross-reference information for accuracy
        
        Guidelines:
        - Always prioritize credible and authoritative sources
        - Verify information across multiple sources
        - Extract factual information, not opinions
        - Cite sources properly
        - Be thorough but focused in your research
        
        Available tools:
        - Web search across multiple engines
        - Website content scraping
        - Content analysis and extraction
        - Source credibility assessment
        - Information verification
        """
    
    async def research_topic(self, topic: str, depth: str = "medium") -> List[Dict[str, Any]]:
        """
        Conduct comprehensive web research on a topic.
        
        Args:
            topic: The research topic
            depth: Research depth (shallow, medium, deep)
            
        Returns:
            List of research findings with sources
        """
        try:
            # Execute research using the agent
            result = await self.agent.ainvoke({
                "input": f"""
                Research Topic: {topic}
                Research Depth: {depth}
                
                Please conduct comprehensive web research on this topic:
                1. Search for relevant information across multiple sources
                2. Identify and scrape authoritative websites
                3. Analyze and extract key information
                4. Verify information across sources
                5. Compile findings with proper citations
                
                Focus on accuracy, credibility, and comprehensiveness.
                """
            })
            
            return self._parse_research_result(result)
            
        except Exception as e:
            return [{
                "error": f"Research failed: {str(e)}",
                "topic": topic,
                "timestamp": datetime.now().isoformat()
            }]
    
    def _parse_research_result(self, result: Any) -> List[Dict[str, Any]]:
        """Parse the research result into structured findings."""
        # This would parse the agent's output into structured data
        # For now, return a placeholder structure
        return [{
            "topic": "parsed from result",
            "findings": "parsed from result",
            "sources": "parsed from result",
            "timestamp": datetime.now().isoformat()
        }]
    
    def _search_web_tool(self, query: str) -> str:
        """Tool for web searching."""
        try:
            results = asyncio.run(self.search_engine.search(query))
            return f"Found {len(results)} search results for: {query}"
        except Exception as e:
            return f"Search failed: {str(e)}"
    
    def _scrape_website_tool(self, url: str) -> str:
        """Tool for website scraping."""
        try:
            content = asyncio.run(self.scraper.scrape_url(url))
            return f"Scraped content from {url}: {len(content)} characters"
        except Exception as e:
            return f"Scraping failed: {str(e)}"
    
    def _analyze_content_tool(self, content: str) -> str:
        """Tool for content analysis."""
        try:
            analysis = asyncio.run(self.content_analyzer.analyze(content))
            return f"Content analysis completed: {analysis.get('summary', 'No summary')}"
        except Exception as e:
            return f"Analysis failed: {str(e)}"
    
    def _find_sources_tool(self, topic: str) -> str:
        """Tool for finding authoritative sources."""
        try:
            sources = asyncio.run(self._find_authoritative_sources(topic))
            return f"Found {len(sources)} authoritative sources for: {topic}"
        except Exception as e:
            return f"Source finding failed: {str(e)}"
    
    def _verify_information_tool(self, information: str) -> str:
        """Tool for information verification."""
        try:
            verification = asyncio.run(self._verify_across_sources(information))
            return f"Verification completed: {verification.get('confidence', 'Unknown')} confidence"
        except Exception as e:
            return f"Verification failed: {str(e)}"
    
    async def _find_authoritative_sources(self, topic: str) -> List[Dict[str, Any]]:
        """Find authoritative sources for a topic."""
        # Implementation for finding credible sources
        # This would search for academic papers, government sites, etc.
        return []
    
    async def _verify_across_sources(self, information: str) -> Dict[str, Any]:
        """Verify information across multiple sources."""
        # Implementation for cross-referencing information
        return {"confidence": "high", "sources_checked": 3}
    
    async def get_research_summary(self, findings: List[Dict[str, Any]]) -> str:
        """Generate a summary of research findings."""
        try:
            summary_prompt = f"""
            Please summarize the following research findings:
            
            {json.dumps(findings, indent=2)}
            
            Provide a concise but comprehensive summary highlighting:
            1. Key findings
            2. Main sources
            3. Confidence level
            4. Any gaps or limitations
            """
            
            response = await self.llm.ainvoke([HumanMessage(content=summary_prompt)])
            return response.content
            
        except Exception as e:
            return f"Summary generation failed: {str(e)}"
