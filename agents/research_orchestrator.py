"""
Research Orchestrator - Main coordinator for autonomous research tasks
"""

import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
import uuid

from langchain.schema import BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langchain.memory import ConversationBufferWindowMemory
from langchain.tools import Tool
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder

from .web_research_agent import WebResearchAgent
from .document_analysis_agent import DocumentAnalysisAgent
from .synthesis_agent import SynthesisAgent
from .quality_control_agent import QualityControlAgent
from core.database import ResearchDatabase
from core.knowledge_base import KnowledgeBase


class ResearchOrchestrator:
    """
    Main orchestrator for autonomous research tasks.
    Coordinates multiple specialized agents to perform comprehensive research.
    """
    
    def __init__(self, 
                 openai_api_key: str,
                 anthropic_api_key: Optional[str] = None,
                 database_url: str = "sqlite:///research.db"):
        """
        Initialize the research orchestrator.
        
        Args:
            openai_api_key: OpenAI API key for language models
            anthropic_api_key: Anthropic API key for Claude models
            database_url: Database connection URL
        """
        self.openai_api_key = openai_api_key
        self.anthropic_api_key = anthropic_api_key
        self.database_url = database_url
        
        # Initialize components
        self.llm = ChatOpenAI(
            model="gpt-4-turbo-preview",
            temperature=0.1,
            api_key=openai_api_key
        )
        
        self.database = ResearchDatabase(database_url)
        self.knowledge_base = KnowledgeBase()
        
        # Initialize specialized agents
        self.web_agent = WebResearchAgent(openai_api_key)
        self.document_agent = DocumentAnalysisAgent(openai_api_key)
        self.synthesis_agent = SynthesisAgent(openai_api_key)
        self.quality_agent = QualityControlAgent(openai_api_key)
        
        # Initialize memory
        self.memory = ConversationBufferWindowMemory(
            k=10,
            return_messages=True,
            memory_key="chat_history"
        )
        
        # Initialize tools
        self.tools = self._create_tools()
        
        # Initialize main agent
        self.agent = self._create_main_agent()
    
    def _create_tools(self) -> List[Tool]:
        """Create tools for the main agent."""
        return [
            Tool(
                name="web_research",
                description="Search the web for information on a given topic",
                func=self._web_research_tool
            ),
            Tool(
                name="analyze_documents",
                description="Analyze uploaded documents for relevant information",
                func=self._analyze_documents_tool
            ),
            Tool(
                name="synthesize_findings",
                description="Synthesize research findings into a comprehensive report",
                func=self._synthesize_findings_tool
            ),
            Tool(
                name="quality_check",
                description="Perform quality control on research outputs",
                func=self._quality_check_tool
            ),
            Tool(
                name="save_research",
                description="Save research findings to the knowledge base",
                func=self._save_research_tool
            )
        ]
    
    def _create_main_agent(self) -> AgentExecutor:
        """Create the main research agent."""
        prompt = ChatPromptTemplate.from_messages([
            ("system", self._get_system_prompt()),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad")
        ])
        
        agent = create_openai_tools_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )
        
        return AgentExecutor(
            agent=agent,
            tools=self.tools,
            memory=self.memory,
            verbose=True,
            handle_parsing_errors=True
        )
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the research orchestrator."""
        return """
        You are an autonomous research intelligence system. Your role is to:
        
        1. Understand research requests and break them down into actionable tasks
        2. Coordinate specialized agents to gather information from multiple sources
        3. Analyze and synthesize findings into comprehensive reports
        4. Ensure quality and accuracy of all research outputs
        5. Maintain context and build upon previous research
        
        Available capabilities:
        - Web research and information gathering
        - Document analysis and extraction
        - Knowledge synthesis and report generation
        - Quality control and fact-checking
        - Knowledge base management
        
        Always prioritize accuracy, completeness, and relevance in your research.
        When in doubt, ask for clarification rather than making assumptions.
        """
    
    async def conduct_research(self, 
                             research_query: str,
                             research_scope: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Conduct comprehensive research on a given topic.
        
        Args:
            research_query: The main research question or topic
            research_scope: Optional scope parameters (sources, depth, etc.)
            
        Returns:
            Dictionary containing research results and metadata
        """
        research_id = str(uuid.uuid4())
        start_time = datetime.now()
        
        try:
            # Initialize research session
            research_session = {
                "id": research_id,
                "query": research_query,
                "scope": research_scope or {},
                "start_time": start_time,
                "status": "in_progress"
            }
            
            # Save initial research session
            await self.database.save_research_session(research_session)
            
            # Execute research using the main agent
            result = await self.agent.ainvoke({
                "input": f"""
                Research Request: {research_query}
                Scope: {research_scope or 'No specific scope provided'}
                
                Please conduct comprehensive research on this topic using all available tools.
                Break down the research into phases:
                1. Information gathering
                2. Analysis and synthesis
                3. Quality control
                4. Report generation
                
                Provide a detailed research report with sources and findings.
                """
            })
            
            # Update research session
            research_session.update({
                "status": "completed",
                "end_time": datetime.now(),
                "result": result
            })
            
            await self.database.update_research_session(research_session)
            
            return {
                "research_id": research_id,
                "query": research_query,
                "result": result,
                "duration": (datetime.now() - start_time).total_seconds(),
                "status": "completed"
            }
            
        except Exception as e:
            # Handle errors gracefully
            research_session.update({
                "status": "failed",
                "error": str(e),
                "end_time": datetime.now()
            })
            
            await self.database.update_research_session(research_session)
            
            return {
                "research_id": research_id,
                "query": research_query,
                "error": str(e),
                "status": "failed"
            }
    
    def _web_research_tool(self, query: str) -> str:
        """Tool for web research."""
        try:
            results = asyncio.run(self.web_agent.research_topic(query))
            return f"Web research completed. Found {len(results)} sources."
        except Exception as e:
            return f"Web research failed: {str(e)}"
    
    def _analyze_documents_tool(self, document_paths: str) -> str:
        """Tool for document analysis."""
        try:
            paths = document_paths.split(",")
            results = asyncio.run(self.document_agent.analyze_documents(paths))
            return f"Document analysis completed. Analyzed {len(results)} documents."
        except Exception as e:
            return f"Document analysis failed: {str(e)}"
    
    def _synthesize_findings_tool(self, findings: str) -> str:
        """Tool for synthesis."""
        try:
            result = asyncio.run(self.synthesis_agent.synthesize_findings(findings))
            return f"Synthesis completed. Generated comprehensive report."
        except Exception as e:
            return f"Synthesis failed: {str(e)}"
    
    def _quality_check_tool(self, content: str) -> str:
        """Tool for quality control."""
        try:
            result = asyncio.run(self.quality_agent.check_quality(content))
            return f"Quality check completed. Score: {result.get('quality_score', 'N/A')}"
        except Exception as e:
            return f"Quality check failed: {str(e)}"
    
    def _save_research_tool(self, research_data: str) -> str:
        """Tool for saving research."""
        try:
            asyncio.run(self.knowledge_base.store_research(research_data))
            return "Research saved to knowledge base successfully."
        except Exception as e:
            return f"Failed to save research: {str(e)}"
    
    async def get_research_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent research history."""
        return await self.database.get_research_sessions(limit=limit)
    
    async def search_knowledge_base(self, query: str) -> List[Dict[str, Any]]:
        """Search the knowledge base for relevant information."""
        return await self.knowledge_base.search(query)
