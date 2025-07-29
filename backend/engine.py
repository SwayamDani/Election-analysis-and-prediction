#!/usr/bin/env python3
import re
import os
import sys
import argparse
from matplotlib.style import context
import requests
from bs4 import BeautifulSoup
from ddgs import DDGS
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import concurrent.futures
import time
import tiktoken
import subprocess
import platform
import asyncio
import aiohttp
from concurrent.futures import ThreadPoolExecutor, as_completed

from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableSequence
from langchain_ollama import OllamaLLM
from rag import EnhancedPoliticalRAG
from crawler import PoliticalIntelligenceCrawler

# Enhanced modules with ultra-tactical professional execution focus (18 slides)
ROADMAP_MODULES = {
    "strategic_foundation": {
        "slides": [1, 2, 3],
        "headers": {
            1: "Campaign Strategy & Current Political Positioning",
            2: "Narrative Framework & Real-Time Messaging Strategy", 
            3: "Caste Engineering & Social Coalition Architecture"
        }
    },
    # "tactical_execution": {
    #     "slides": [4, 5, 6],
    #     "headers": {
    #         4: "Alliance Management & Seat Sharing Negotiations",
    #         5: "Regional Warfare Strategy & Ground Campaign Operations",
    #         6: "Digital Ecosystem & Brand Warfare Strategy"
    #     }
    # },
    # "demographic_warfare": {
    #     "slides": [7, 8, 9],
    #     "headers": {
    #         7: "Women & Youth Vote Strategy",
    #         8: "Education Issue Reframe & Policy Warfare",
    #         9: "Symbolic Leadership Actions & Image Management"
    #     }
    # },
    # "communication_operations": {
    #     "slides": [10, 11, 12],
    #     "headers": {
    #         10: "Influencers & Speech Coaching Operations",
    #         11: "Counter-Narrative Playbook & Opposition Neutralization",
    #         12: "Media & Content Plan - Information Warfare"
    #     }
    # },
    # "operational_warfare": {
    #     "slides": [13, 14, 15],
    #     "headers": {
    #         13: "Candidate Selection Methodology & Cadre War Machine",
    #         14: "Manifesto Engineering & Policy Commitment Strategy",
    #         15: "Command Center Operations & Intelligence Warfare"
    #     }
    # },
    # "victory_framework": {
    #     "slides": [16, 17, 18],
    #     "headers": {
    #         16: "Resource Mobilization & Financial War Chest Strategy",
    #         17: "Victory Timeline & Phase-wise Battle Plan",
    #         18: "Victory Metrics & Battle Contingency Operations"
    #     }
    # },
    # "digital_warfare_ecosystem": {
    #     "slides": [19, 20, 21, 22],
    #     "headers": {
    #         19: "Social Media Intelligence & Platform Strategy",
    #         20: "Influencer Ecosystem & Community Mobilization",
    #         21: "Viral Content & Hashtag Warfare Strategy",
    #         22: "Digital Analytics & Social Listening Operations"
    #     }
    # },
    # "micro_targeting_campaigns": {
    #     "slides": [23, 24, 25, 26],
    #     "headers": {
    #         23: "Demographic-Specific Social Campaigns",
    #         24: "Regional Language & Cultural Content Strategy",
    #         25: "Opposition Counter-Narrative Digital Operations",
    #         26: "Crisis Management & Rapid Response Digital Protocols"
    #     }
    # }
}

class OllamaRoadmapEngine:
    def __init__(self,
                 model_name: str = "political-llama-3.1-8b",
                 sample_file: str = None,
                 temperature: float = 0.7,
                 db_path: str = "political_data.db",
                 base_url: str = "http://localhost:11434",
                 finetuned_model_path: str = "political-llama-3.1-8b-working"):
        
        self.model_name = model_name
        self.base_url = base_url
        self.finetuned_model_path = finetuned_model_path
        
        # Setup fine-tuned model in Ollama if not already exists
        self._setup_finetuned_model()
        
        # Check Ollama connection and model availability
        self._verify_ollama_setup()
        
        # Initialize Ollama LLM with optimized parameters for political analysis
        self.llm = OllamaLLM(
            model=self.model_name,
            base_url=base_url,
            temperature=temperature,
            num_predict=2000,
            top_k=40,
            top_p=0.9,
            repeat_penalty=1.1,
            stop=["</s>", "<|end|>", "<|endoftext|>", "<|eot_id|>"]
        )
        
        # Token management
        try:
            self.tokenizer = tiktoken.get_encoding("cl100k_base")
        except:
            self.tokenizer = None
        
        # Initialize database
        self.db_path = db_path
        self._setup_database()
        
        # Load and compress sample data
        if sample_file:
            self.sample_slides = self._load_and_compress_sample(sample_file)
        else:
            self.sample_slides = {}
        
        # Setup chains with token awareness
        self._setup_token_aware_chains()

        # FIXED: Initialize RAG system properly
        
        self.rag_enabled = True
        print("🔗 Enhanced RAG system with crawler integration enabled")
        
        # Initialize crawler
        self.crawler = PoliticalIntelligenceCrawler()
        
        # Data collection status
        self.data_collected = {
            "historical": False,
            "sentiment": False,
            "current_events": False,
            "demographic": False
        }

    def _setup_finetuned_model(self):
        """Setup the fine-tuned model in Ollama"""
        print("🔧 Setting up fine-tuned political model...")
        
        # Check if the fine-tuned model directory exists
        if not os.path.exists(self.finetuned_model_path):
            print(f"❌ Fine-tuned model directory not found: {self.finetuned_model_path}")
            print("Using default model instead...")
            self.model_name = "llama3.1:8b"
            return
        
        # Check if model is already created in Ollama
        try:
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                model_names = [model["name"] for model in models]
                
                if self.model_name in model_names:
                    print(f"✅ Fine-tuned model '{self.model_name}' already exists in Ollama")
                    return
        except:
            pass
        
        # Create the model from Modelfile
        modelfile_path = os.path.join(self.finetuned_model_path, "Modelfile")
        if os.path.exists(modelfile_path):
            print(f"📦 Creating fine-tuned model '{self.model_name}' in Ollama...")
            try:
                # Change to the model directory to ensure relative paths work
                original_cwd = os.getcwd()
                os.chdir(self.finetuned_model_path)
                
                # Use subprocess to call ollama create
                result = subprocess.run([
                    "ollama", "create", self.model_name, "-f", "Modelfile"
                ], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=600)
                
                # Restore original working directory
                os.chdir(original_cwd)
                
                if result.returncode == 0:
                    print(f"✅ Successfully created fine-tuned model '{self.model_name}'")
                else:
                    print(f"❌ Failed to create model: {result.stderr}")
                    print("Using default model instead...")
                    self.model_name = "llama3.1:8b"
                    
            except subprocess.TimeoutExpired:
                print("⏰ Model creation timed out. Using default model...")
                self.model_name = "llama3.1:8b"
                os.chdir(original_cwd)
            except FileNotFoundError:
                print("❌ Ollama CLI not found. Please ensure Ollama is installed and in PATH.")
                print("Using default model instead...")
                self.model_name = "llama3.1:8b"
            except Exception as e:
                print(f"❌ Error creating model: {e}")
                print("Using default model instead...")
                self.model_name = "llama3.1:8b"
                os.chdir(original_cwd)
        else:
            print(f"❌ Modelfile not found in {self.finetuned_model_path}")
            print("Using default model instead...")
            self.model_name = "llama3.1:8b"

    def _verify_ollama_setup(self):
        """Verify Ollama is running and model is available"""
        try:
            # Check if Ollama is running
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code != 200:
                raise Exception("Ollama server not responding")
            
            # Check if requested model is available
            models = response.json().get("models", [])
            model_names = [model["name"] for model in models]
            
            # Handle both exact match and :latest tag variants
            model_found = (self.model_name in model_names or 
                          f"{self.model_name}:latest" in model_names)
            
            if not model_found:
                print(f"🔄 Model '{self.model_name}' not found. Available models:")
                for model in model_names:
                    print(f"   - {model}")
                
            else:
                print(f"✅ Ollama model '{self.model_name}' ready")
                
        except requests.exceptions.RequestException:
            print("❌ Ollama not running. Please start Ollama:")
            print("   Windows: Start Ollama from Start Menu")
            print("   macOS: Run 'ollama serve' in terminal")
            print("   Linux: Run 'systemctl start ollama' or 'ollama serve'")
            sys.exit(1)
        except Exception as e:
            print(f"❌ Ollama setup error: {e}")
            sys.exit(1)

    def _count_tokens(self, text: str) -> int:
        """Estimate token count"""
        if self.tokenizer:
            return len(self.tokenizer.encode(text))
        else:
            # Rough estimation: 1 token ≈ 4 characters
            return len(text) // 4

    def _truncate_to_tokens(self, text: str, max_tokens: int) -> str:
        """Truncate text to fit within token limit"""
        if self._count_tokens(text) <= max_tokens:
            return text
        
        # Binary search to find optimal truncation point
        words = text.split()
        left, right = 0, len(words)
        
        while left < right:
            mid = (left + right + 1) // 2
            candidate = " ".join(words[:mid])
            if self._count_tokens(candidate) <= max_tokens:
                left = mid
            else:
                right = mid - 1
        
        return " ".join(words[:left]) + "..."

    def _setup_database(self):
        """Create lightweight political database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Simplified tables for token efficiency
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS analysis_cache (
                id INTEGER PRIMARY KEY,
                query_hash TEXT UNIQUE,
                analysis_type TEXT,
                content TEXT,
                tokens_used INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS generation_log (
                id INTEGER PRIMARY KEY,
                party TEXT,
                election TEXT,
                state TEXT,
                module_name TEXT,
                slide_number INTEGER,
                tokens_used INTEGER,
                status TEXT,
                model_used TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Social media analytics tracking table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS social_media_analytics (
                id INTEGER PRIMARY KEY,
                party TEXT,
                election TEXT,
                state TEXT,
                category TEXT,
                influencers_found INTEGER,
                hashtags_found INTEGER,
                campaigns_generated INTEGER,
                analysis_quality TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()

    def _setup_token_aware_chains(self):
        """Setup chains with tactical execution focus"""
        
        # Ultra-detailed slide generation template for professional tactical execution
        slide_template = """You are a senior political strategist creating a tactical execution roadmap based on CURRENT political intelligence for a professional political campaign.
REAL-TIME INTELLIGENCE BRIEFING:
{rag_strategic_context}
TACTICAL REFERENCE (this is something made by a political analyst use the sample text as a reference as building block for your response, do not use it as adata, it is just an example):
{sample_text}
MISSION: Create ultra-detailed tactical execution plan for "{header}" - {party}'s {election} campaign {scope} based on CURRENT political climate and SOCIAL MEDIA intelligence.
EXECUTION REQUIREMENTS:
- 1500-2000 words with granular tactical details based on RECENT developments
- Address CURRENT controversies with specific response strategies
- Include branded initiatives with memorable names and detailed implementation
- INCORPORATE social media strategies, influencer collaborations, and hashtag campaigns
- You can suggest creating specific apps, events, programs, social media campaigns with timelines
- Respond to LATEST opposition activities with counter-strategies
- Provide micro-level caste/community strategies with vote-share targets
- Include SOCIAL MEDIA execution schedules and influencer engagement plans
- War room operational procedures with roles and responsibilities
- Risk mitigation with specific contingency triggers
- Success metrics with precise measurement methods including SOCIAL MEDIA KPIs
FORMAT STRUCTURE:
{header}
Current Political Context & Opportunity Assessment
[1-2 sentences on current developments and strategic implications]
Tactical Execution Framework
[Detailed operational plan with specific branded initiatives including SOCIAL MEDIA campaigns]
Social Media Strategy Implementation
[Detailed influencer collaboration, hashtag campaigns, platform-specific strategies]
Micro-Implementation Strategy
[Granular execution details with specific roles, costs, timelines, and SOCIAL MEDIA schedules]
Opposition Counter-Strategy
[Specific responses to current opposition activities and threats including DIGITAL warfare]
Community Micro-Targeting
[Caste/community specific strategies with vote-share projections and SOCIAL MEDIA targeting]
Daily Implementation Schedule
[Day-by-day execution plan with milestones including SOCIAL MEDIA calendar]
War Room Operations & Monitoring
[Real-time tracking systems and adjustment protocols including SOCIAL MEDIA monitoring]
Success Metrics & Performance Tracking
[Specific KPIs with measurement methodology and trigger points including SOCIAL MEDIA analytics]
Risk Mitigation & Contingency Plans
[Threat assessment with specific response protocols including SOCIAL MEDIA crisis management]
[Begin ultra-comprehensive tactical analysis with professional consultant-level detail including comprehensive social media strategy]"""
        
        self.slide_prompt = PromptTemplate(
            template=slide_template,
            current_date=datetime.now().strftime("%Y-%m-%d"),

            input_variables=[
                "rag_strategic_context", "sample_text", "header", 
                "party", "election", "scope", "current_date"
            ]
        )

    def _load_and_compress_sample(self, path: str) -> Dict:
        """Load and compress sample data efficiently"""
        with open(path, encoding="utf-8") as f:
            text = f.read()
        
        pattern = re.compile(r"Slide\s+(\d+):(.*?)(?=(?:Slide\s+\d+:)|\Z)", re.S)
        slides = {}
        
        for num, body in pattern.findall(text):
            slide_num = int(num)
            # Extract key strategic points
            compressed = self._extract_strategic_points(body.strip())
            slides[slide_num] = compressed
            
        return slides

    def _extract_strategic_points(self, text: str) -> str:
        """Extract strategic points from sample text"""
        lines = text.split('\n')
        strategic_points = []
        
        for line in lines:
            line = line.strip()
            if (line and 
                (line.startswith('•') or 
                 line.startswith('-') or
                 ':' in line[:80] or
                 any(keyword in line.lower()[:150] for keyword in 
                     ['strategy', 'target', 'focus', 'approach', 'framework', 
                      'coalition', 'campaign', 'messaging', 'mobilization']))):
                strategic_points.append(line[:200])
                if len(strategic_points) >= 8:
                    break
        
        return '\n'.join(strategic_points)

    def generate_comprehensive_roadmap(self, party: str, election: str, state: str = None) -> Dict:
        """FIXED: Generate comprehensive roadmap with proper RAG integration"""
        
        scope = "pan-India" if election == "loksabha" else f"in {state}"
        
        print(f"🚀 ENHANCED ROADMAP GENERATION WITH RAG INTEGRATION")
        print(f"🤖 Model: {self.model_name}")
        print(f"🎯 Target: {party} {election} {scope}")
        print(f"🧠 RAG: Enhanced intelligence integration")
        print("=" * 70)
        
        # PHASE 1: Collect real-time crawler data
        print("📡 Collecting real-time political intelligence...")
        collection_start = time.time()
        crawler_data = self.crawler.collect_comprehensive_data(party, election, state)
        print ("\033[2J\033[H")  # Clear console for better visibility
        collection_end = time.time()
        

        print(f"✅ Crawler data collected in {collection_end - collection_start:.2f} seconds")
        
        
        print(f"\n🎯 GENERATING ROADMAP WITH ENHANCED INTELLIGENCE...")
        generation_start = time.time()
        
        roadmap = {}
        total_tokens_used = 0
        
        # Generate modules sequentially for quality
        for module_name, module_info in ROADMAP_MODULES.items():
            print(f"\n🔄 {module_name.replace('_', ' ').title()}...")
            roadmap[module_name] = {}
            
            for slide_num in module_info["slides"]:
                header = module_info["headers"][slide_num]
                sample = self.sample_slides.get(slide_num, "No sample available")
                
                print(f"   📝 Slide {slide_num}: {header}")
                
                try:
                    strategy_query = f"{header} for {party} for 2025 election {state} current political strategy campaign intelligence"
                    data_sources = {
                        "survey": "./data/political_survey_database.json",
                        "party_data": "./data/party_profiles.json",
                        "electoral_history": "./data/party_profiles.json"
                    }
                    rag = EnhancedPoliticalRAG(data_sources=data_sources)
                    session_id = rag.ingest_crawler_data(crawler_data, party, election, state)
                    rag_context = rag.search_real_time_intelligence(
                        f"{party} recent developments ground sentiment", top_k=7
                    )

                    self.slide_prompt = self.slide_prompt.partial(
                        rag_strategic_context=rag_context,
                        sample_text=sample,
                        header=header,
                        party=party,
                        election=election,
                        scope=scope
                    )

                    chain = self.slide_prompt | self.llm
                    
                    slide_content = chain.invoke({
                        "rag_strategic_context": rag_context,  # Increased context window
                        "sample_text": sample,
                        "header": header,
                        "party": party,
                        "election": election,
                        "scope": scope
                    })
                    
                    # Clean up the output
                    slide_content = self._clean_slide_content(slide_content)
                    
                    roadmap[module_name][slide_num] = {
                        "header": header,
                        "content": slide_content,
                        "status": "Generated",
                        "generation_method": "Enhanced RAG",
                        "rag_context_used": len(rag_context),
                        "session_id": session_id
                    }
                    
                    tokens_used = self._count_tokens(slide_content)
                    total_tokens_used += tokens_used
                    
                    # Log generation
                    state_name = state if state else (scope.split()[-1] if 'in' in scope else None)
                    self._log_generation(party, election, state_name, module_name, 
                                       slide_num, tokens_used, "Success")
                    
                    print(f"   ✅ Generated ({tokens_used} tokens, {len(rag_context)} context chars)")
                    
                except Exception as e:
                    error_msg = f"Generation failed: {str(e)[:300]}"
                    roadmap[module_name][slide_num] = {
                        "header": header,
                        "content": error_msg,
                        "status": "Failed",
                        "generation_method": "Enhanced RAG",
                        "session_id": session_id
                    }
                    
                    state_name = state if state else (scope.split()[-1] if 'in' in scope else None)
                    self._log_generation(party, election, state_name, module_name, 
                                       slide_num, 0, "Failed")
                    
                    print(f"   ❌ Failed: {str(e)[:100]}")
        
        generation_end = time.time()
        
        total_time = (collection_end - collection_start) + (generation_end - generation_start)
        
        print(f"\n📈 Roadmap generation completed in {generation_end - generation_start:.2f} seconds")
        print(f"🎯 Total processing time: {total_time:.2f} seconds")
        
        # Get RAG statistics
        rag_stats = rag.get_source_statistics()
        
        # Add comprehensive summary
        roadmap["generation_summary"] = {
            "model_used": self.model_name,
            "total_tokens_used": total_tokens_used,
            "data_collection_time": f"{collection_end - collection_start:.2f}s",
            "generation_time": f"{generation_end - generation_start:.2f}s",
            "total_processing_time": f"{total_time:.2f}s",
            "data_collection_method": "Comprehensive Crawler",
            "slide_generation_method": "Enhanced RAG Sequential",
            "rag_integration": f"{rag_context}",
            "rag_session_id": session_id,
            "rag_documents_total": rag_stats['total_documents'],
            "rag_realtime_categories": len(rag_stats['crawler_categories']),
            "timestamp": datetime.now().isoformat(),
            "status": "Complete"
        }
        
        return roadmap

    def _clean_slide_content(self, content: str) -> str:
        """Clean and format slide content"""
        # Remove any unwanted prefixes or artifacts
        content = re.sub(r'^.*?\*\*[^*]+\*\*\s*', '', content, flags=re.MULTILINE)
        content = re.sub(r'^\[Begin[^\]]*\]\s*', '', content)
        content = content.strip()
        
        return content

    def _log_generation(self, party: str, election: str, state: str, 
                       module: str, slide: int, tokens: int, status: str):
        """Log generation statistics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO generation_log 
                (party, election, state, module_name, slide_number, tokens_used, status, model_used)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (party, election, state, module, slide, tokens, status, self.model_name))
            
            conn.commit()
            conn.close()
        except:
            pass  # Fail silently for logging

    def export_comprehensive_roadmap(self, roadmap: Dict, party: str, 
                                   election: str, output_file: str):
        """Export comprehensive roadmap with all analytics"""
        
        with open(output_file, 'w', encoding='utf-8') as f:
            # Header
            f.write(f"# ENHANCED RAG POLITICAL ROADMAP\n")
            f.write(f"## {party.upper()} {election.upper()} STRATEGY\n")
            f.write("=" * 80 + "\n\n")
            
            # Generation info
            summary = roadmap.get("generation_summary", {})
            f.write("## GENERATION DETAILS\n")
            f.write(f"Model Used: {summary.get('model_used', 'Unknown')}\n")
            f.write(f"RAG Integration: {summary.get('rag_integration', 'Unknown')}\n")
            f.write(f"Total Documents: {summary.get('rag_documents_total', 'Unknown')}\n")
            f.write(f"Realtime Categories: {summary.get('rag_realtime_categories', 'Unknown')}\n")
            f.write(f"Session ID: {summary.get('rag_session_id', 'Unknown')}\n")
            f.write(f"Total Tokens: {summary.get('total_tokens_used', 'Unknown')}\n")
            f.write(f"Generated: {summary.get('timestamp', 'Unknown')}\n")
            f.write(f"Status: {summary.get('status', 'Unknown')}\n\n")
            
            # Timing breakdown
            f.write("## PROCESSING PERFORMANCE\n")
            f.write(f"Data Collection: {summary.get('data_collection_time', 'Unknown')}\n")
            f.write(f"RAG Ingestion: {summary.get('rag_ingestion_time', 'Unknown')}\n")
            f.write(f"Slide Generation: {summary.get('generation_time', 'Unknown')}\n")
            f.write(f"Total Time: {summary.get('total_processing_time', 'Unknown')}\n\n")
            
            # Detailed roadmap
            f.write("## ENHANCED RAG STRATEGIC ROADMAP\n")
            f.write("=" * 60 + "\n\n")
            
            for module_name, slides in roadmap.items():
                if module_name == "generation_summary":
                    continue
                    
                f.write(f"### {module_name.upper().replace('_', ' ')}\n")
                f.write("-" * 50 + "\n\n")
                
                for slide_num, slide_data in slides.items():
                    f.write(f"#### Slide {slide_num}: {slide_data['header']}\n")
                    f.write(f"*Generation: {slide_data['status']} | Method: {slide_data.get('generation_method', 'Unknown')}*\n")
                    f.write(f"*RAG Context: {slide_data.get('rag_context_used', 0)} chars*\n\n")
                    f.write(slide_data['content'] + "\n\n")
                    f.write("-" * 30 + "\n\n")

def main():
    parser = argparse.ArgumentParser(
        description="Enhanced Ollama Political Roadmap Generator with RAG Integration"
    )
    parser.add_argument("-m", "--model", 
                       default="political-llama-3.1-8b",
                       help="Ollama model name (default: political-llama-3.1-8b)")
    parser.add_argument("-i", "--sample-file", 
                       help="Sample roadmap file (optional)")
    parser.add_argument("-p", "--party", required=True,
                       help="Political party name")
    parser.add_argument("-e", "--election", 
                       choices=["loksabha", "vidhansabha"], 
                       required=True)
    parser.add_argument("-s", "--state", 
                       help="State (required for vidhansabha)")
    parser.add_argument("-o", "--output", 
                       default="enhanced_rag_roadmap.txt")
    parser.add_argument("-d", "--database", 
                       default="enhanced_rag_analytics.db")
    parser.add_argument("--base-url",
                       default="http://localhost:11434",
                       help="Ollama server URL")
    parser.add_argument("--temperature",
                       type=float,
                       default=0.7,
                       help="Model temperature (0.0-1.0)")
    
    args = parser.parse_args()

    if args.election == "vidhansabha" and not args.state:
        print("❌ Error: State required for vidhansabha elections")
        sys.exit(1)

    print("🚀 INITIALIZING ENHANCED RAG POLITICAL ROADMAP ENGINE")
    print("=" * 60)
    print(f"🤖 Model: {args.model}")
    print(f"🧠 RAG: Enhanced with real-time intelligence")
    print(f"🎯 Party: {args.party}")
    print(f"📊 Election: {args.election}")
    print(f"🌍 Scope: {args.state if args.state else 'Pan-India'}")
    print(f"💾 Database: {args.database}")
    print(f"📄 Output: {args.output}")
    print("=" * 60)
    
    try:
        engine = OllamaRoadmapEngine(
            model_name=args.model,
            sample_file=args.sample_file,
            db_path=args.database,
            temperature=args.temperature,
            base_url=args.base_url
        )
        
        # Generate comprehensive roadmap with enhanced RAG
        roadmap = engine.generate_comprehensive_roadmap(
            args.party, 
            args.election, 
            args.state
        )
        
        # Export results
        engine.export_comprehensive_roadmap(
            roadmap, 
            args.party, 
            args.election, 
            args.output
        )
        
        summary = roadmap.get("generation_summary", {})
        print(f"\n🎉 ENHANCED RAG ROADMAP GENERATION COMPLETE!")
        print(f"🤖 Model Used: {summary.get('model_used', 'Unknown')}")
        print(f"🧠 RAG Integration: {summary.get('rag_integration', 'Unknown')}")
        print(f"📊 Total Documents: {summary.get('rag_documents_total', 'Unknown')}")
        print(f"🔴 Realtime Categories: {summary.get('rag_realtime_categories', 'Unknown')}")
        print(f"🔗 Session ID: {summary.get('rag_session_id', 'Unknown')}")
        print(f"📊 Total Tokens: {summary.get('total_tokens_used', 'Unknown')}")
        print(f"📄 Output File: {args.output}")
        print(f"💾 Analytics DB: {args.database}")
        print("=" * 60)
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()