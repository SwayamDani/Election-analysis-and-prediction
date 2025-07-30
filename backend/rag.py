#!/usr/bin/env python3
"""
Enhanced Political RAG System - COMPLETE FIXED VERSION
Properly extracts strategic intelligence from crawler.py output format
"""

import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from typing import Dict, List, Tuple, Optional
import sqlite3
from datetime import datetime, timedelta
import os
import re
from collections import Counter
import hashlib
import uuid

class EnhancedPoliticalRAG:
    """Enhanced RAG system that properly processes crawler data and extracts meaningful intelligence"""

    def __init__(self, data_sources: Dict[str, str], db_path: str = "database/enhanced_rag_analytics.db"):
        print("🏗️ Initializing Enhanced Political RAG with CRAWLER-OPTIMIZED Intelligence Extraction...")
        
        self.encoder = SentenceTransformer('all-MiniLM-L6-v2')
        self.documents = []
        self.index = None
        self.db_path = db_path
        self.data_sources = data_sources
        
        # Track crawler data sessions
        self.current_session_id = None
        self.crawler_data_loaded = False
        
        # Enhanced political keywords for any Indian party
        self.political_keywords = {
            'electoral_themes': [
                'विकास', 'development', 'रोजगार', 'employment', 'भ्रष्टाचार', 'corruption',
                'महंगाई', 'inflation', 'किसान', 'farmer', 'युवा', 'youth', 'महिला', 'women'
            ],
            'party_activities': [
                'रैली', 'rally', 'सभा', 'meeting', 'चुनाव', 'election', 'प्रचार', 'campaign',
                'घोषणा', 'announcement', 'वादा', 'promise', 'नीति', 'policy'
            ],
            'sentiment_indicators': [
                'समर्थन', 'support', 'विरोध', 'opposition', 'गुस्सा', 'anger', 'खुशी', 'happy',
                'निराशा', 'disappointment', 'उम्मीद', 'hope', 'चिंता', 'concern'
            ],
            'caste_community': [
                'जाति', 'caste', 'समुदाय', 'community', 'ब्राह्मण', 'brahmin', 'ओबीसी', 'obc',
                'दलित', 'dalit', 'मुस्लिम', 'muslim', 'अल्पसंख्यक', 'minority'
            ]
        }
        
        # Load static data sources
        self._load_static_data_sources(data_sources)
        self._setup_enhanced_database()
        self._build_search_index()
        
        print(f"✅ Enhanced RAG system ready with {len(self.documents)} documents")
    
    def ingest_crawler_data(self, crawler_data: Dict, party: str, election: str, 
                           state: str = None, session_id: str = None) -> str:
        """Ingest real-time crawler data into RAG system"""
        if session_id is None:
            session_id = f"crawler_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{str(uuid.uuid4())[:8]}"
        
        self.current_session_id = session_id
        print(f"📥 Ingesting crawler data for session: {session_id}")
        print(f"🎯 Context: {party} {election} {state or 'National'}")
        
        # Store raw crawler data
        self._store_crawler_session(session_id, crawler_data, party, election, state)
        
        # Process crawler data into searchable documents
        new_documents = self._process_crawler_data(crawler_data, party, election, state, session_id)
        
        # Add to existing documents
        self.documents.extend(new_documents)
        
        # Rebuild search index with new data
        self._rebuild_search_index()
        
        self.crawler_data_loaded = True
        
        print(f"✅ Ingested {len(new_documents)} real-time intelligence documents")
        print(f"📊 Total documents now: {len(self.documents)}")
        
        return session_id
    
    def _process_crawler_data(self, crawler_data: Dict, party: str, election: str, 
                             state: str, session_id: str) -> List[Dict]:
        """Process crawler data into structured RAG documents with better intelligence extraction"""
        
        new_documents = []
        timestamp = datetime.now().isoformat()
        
        for category, content in crawler_data.items():
            if not content or content.strip() == "":
                continue
            
            # Create comprehensive document for each intelligence category
            doc = self._create_enhanced_crawler_document(
                category, content, party, election, state, session_id, timestamp
            )
            
            if doc:
                new_documents.append(doc)
        
        return new_documents
    
    def _create_enhanced_crawler_document(self, category: str, content: str, party: str, 
                                        election: str, state: str, session_id: str, timestamp: str) -> Dict:
        """Create enhanced RAG document with crawler-optimized intelligence extraction"""
        
        # Clean and extract key insights from content
        cleaned_content = self._clean_crawler_content(content)
        if len(cleaned_content) < 50:  # Skip very short content
            return None
        
        # Extract meaningful strategic insights (CRAWLER-OPTIMIZED VERSION)
        strategic_insights = self._extract_strategic_insights_fixed(cleaned_content, category, party)
        
        # Generate political tags
        political_tags = self._extract_political_tags_from_content(cleaned_content, category, party)
        
        # Create searchable summary with party-specific content
        searchable_text = self._create_enhanced_searchable_text(
            category, cleaned_content, strategic_insights, party, election, state
        )
        
        # Generate unique document ID
        doc_id = f"CRAWLER_{category.upper()}_{session_id}_{str(uuid.uuid4())[:8]}"
        
        return {
            'question_id': doc_id,
            'question_text': f"Real-time {category.replace('_', ' ')} intelligence for {party} {election}",
            'strategic_insight': strategic_insights,
            'searchable_text': searchable_text,
            'raw_data': {
                'original_content': content,
                'cleaned_content': cleaned_content,
                'category': category,
                'party': party,
                'election': election,
                'state': state,
                'timestamp': timestamp
            },
            'political_tags': political_tags,
            'data_source': 'real_time_crawler',
            'session_id': session_id,
            'freshness_score': 1.0,
            'category': category,
            'geographic_scope': state or 'national'
        }
    
    def _extract_strategic_insights_fixed(self, content: str, category: str, party: str) -> str:
        """CRAWLER-OPTIMIZED: Extract strategic insights from crawler content format"""
        
        if not content or len(content.strip()) < 100:
            return f"MINIMAL_DATA: {category.replace('_', ' ').title()} requires deeper monitoring"
        
        content_lower = content.lower()
        party_lower = party.lower()
        insights = []
                
        # Handle your crawler's specific content format with markers
        content_segments = self._parse_crawler_segments(content)
        
        for segment in content_segments:
            segment_insights = self._extract_from_segment(segment, party, category)
            insights.extend(segment_insights)
        
        # Remove duplicates and prioritize
        unique_insights = list(dict.fromkeys(insights))
        
        if unique_insights:
            return " | ".join(unique_insights[:3])
        else:
            return self._extract_fallback_from_crawler_content(content, category, party)
    
    def _parse_crawler_segments(self, content: str) -> List[Dict]:
        """Parse crawler's specific content format with SOURCE BREAK and INTELLIGENCE BREAK markers"""
        
        segments = []
        
        # Split by crawler's markers
        source_sections = content.split("---SOURCE BREAK---")
        
        for section in source_sections:
            if not section.strip():
                continue
                
            # Further split by intelligence breaks
            intel_sections = section.split("---INTELLIGENCE BREAK---")
            
            for intel_section in intel_sections:
                if len(intel_section.strip()) > 100:
                    # Extract metadata from format
                    segment_info = self._extract_segment_metadata(intel_section)
                    segments.append(segment_info)
        
        return segments
    
    def _extract_segment_metadata(self, segment: str) -> Dict:
        """Extract metadata from crawler's content segments"""
        
        lines = segment.strip().split('\n')
        
        # Extract title (first line, often with language markers)
        title = ""
        content_text = ""
        source = ""
        content_type = "UNKNOWN"
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Extract language/content type markers like [HINDI-FULL] or [SNIPPET]
            if line.startswith('[') and ']' in line and i == 0:
                marker_match = re.match(r'\[(.*?)\](.+)', line)
                if marker_match:
                    content_type = marker_match.group(1)
                    title = marker_match.group(2).strip()
            
            # Extract source
            elif line.startswith('Source:'):
                source = line.replace('Source:', '').strip()
            
            # Extract main content
            elif len(line) > 30 and not line.startswith('Source:'):
                content_text += line + " "
        
        return {
            'title': title,
            'content': content_text.strip(),
            'source': source,
            'content_type': content_type,
            'full_segment': segment
        }
    
    def _extract_from_segment(self, segment: Dict, party: str, category: str) -> List[str]:
        """Extract strategic insights from a parsed content segment"""
        
        insights = []
        title = segment.get('title', '')
        content = segment.get('content', '')
        content_type = segment.get('content_type', '')
        
        # Combine title and content for analysis
        full_text = f"{title} {content}".lower()
        
        # 1. LEADERSHIP INTELLIGENCE (specific to crawler content)
        if 'lalu' in full_text and ('re-elected' in full_text or 'president' in full_text):
            insights.append(f"LEADERSHIP_CONSOLIDATION: Lalu Prasad re-elected RJD president, strengthening organizational control")
        
        if 'tejashwi' in full_text:
            if 'consultation' in full_text or 'decision' in full_text:
                insights.append(f"SUCCESSION_STRATEGY: Tejashwi Yadav positioned as key decision-maker in party hierarchy")
            elif 'popular' in full_text or 'preferred' in full_text:
                insights.append(f"LEADERSHIP_APPEAL: Tejashwi Yadav showing strong public preference/support")
            elif 'boycott' in full_text:
                insights.append(f"CRISIS_STRATEGY: Tejashwi Yadav threatens election boycott as pressure tactic")
        
        # 2. ELECTORAL INTELLIGENCE (from polling content)
        percentage_matches = re.findall(r'(\d+(?:\.\d+)?)\s*(?:%|percent)', full_text)
        if percentage_matches:
            percentages = [float(p) for p in percentage_matches if 10 < float(p) < 60]
            if percentages:
                max_percentage = max(percentages)
                insights.append(f"POLLING_PERFORMANCE: {party} polling at {max_percentage}% - significant electoral position")
        
        seat_matches = re.findall(r'(\d+)\s*seat', full_text)
        if seat_matches:
            seat_numbers = [int(s) for s in seat_matches if s.isdigit() and int(s) > 10]
            if seat_numbers:
                max_seats = max(seat_numbers)
                insights.append(f"ELECTORAL_PROJECTION: {party} projected for {max_seats} seats - major impact potential")
        
        # 3. SURVEY & CANDIDATE INTELLIGENCE
        if 'survey' in full_text and 'candidate' in full_text:
            insights.append(f"CANDIDATE_PREPARATION: {party} conducting systematic candidate identification surveys")
        
        if 'candidate selection' in full_text or 'nomination' in full_text:
            insights.append(f"ELECTORAL_STRATEGY: {party} active candidate selection/nomination process")
        
        # 4. CONTROVERSY & CRISIS INTELLIGENCE
        if 'boycott' in full_text and 'election' in full_text:
            insights.append(f"CRISIS_STRATEGY: {party} threatening election boycott as pressure tactic")
        
        if 'special intensive revision' in full_text or 'voter list' in full_text:
            insights.append(f"ELECTORAL_DISPUTE: {party} protesting voter registration process - institutional challenge")
        
        if 'jungle raj' in full_text:
            insights.append(f"REPUTATION_CHALLENGE: Opposition using 'jungle raj' narrative against {party}")
        
        # 5. ALLIANCE & OPPOSITION INTELLIGENCE
        opposition_mentions = self._detect_opposition_parties(full_text, party)
        if opposition_mentions:
            if 'alliance' in full_text or 'coalition' in full_text:
                insights.append(f"ALLIANCE_DYNAMICS: {party} coalition activity involving {opposition_mentions[0]}")
            elif any(word in full_text for word in ['attack', 'criticism', 'against', 'vs']):
                insights.append(f"OPPOSITION_WARFARE: {opposition_mentions[0]} vs {party} political confrontation")
            else:
                insights.append(f"COMPETITIVE_LANDSCAPE: Multi-party dynamics - {party} vs {opposition_mentions[0]}")
        
        # 6. DEMOGRAPHIC & COMMUNITY INTELLIGENCE
        if 'women' in full_text and ('voter' in full_text or 'support' in full_text):
            insights.append(f"GENDER_STRATEGY: {party} women voter mobilization/outreach strategy")
        
        if 'youth' in full_text and 'vote' in full_text:
            insights.append(f"YOUTH_ENGAGEMENT: {party} youth demographic electoral strategy")
        
        # 7. POLICY & WELFARE INTELLIGENCE
        budget_matches = re.findall(r'(?:₹|rs\.?)\s*(\d+(?:,\d+)*)\s*(?:crore|lakh)', full_text)
        if budget_matches:
            amount = budget_matches[0]
            insights.append(f"FINANCIAL_COMMITMENT: {party} announces ₹{amount} crore budget allocation")
        
        if any(word in full_text for word in ['scheme', 'welfare', 'program', 'benefit', 'subsidy']):
            insights.append(f"WELFARE_INITIATIVE: {party} promoting voter-targeted welfare programs")
        
        # 8. REGIONAL INTELLIGENCE
        if 'bihar' in full_text and 'assembly' in full_text:
            insights.append(f"REGIONAL_FOCUS: {party} specifically targeting Bihar assembly elections")
        
        # 9. MEDIA & DIGITAL INTELLIGENCE
        if 'social media' in full_text or 'digital' in full_text:
            insights.append(f"DIGITAL_STRATEGY: {party} social media/digital campaign intelligence")
        
        if 'viral' in full_text or 'trending' in full_text:
            insights.append(f"VIRAL_CONTENT: {party} content achieving viral/trending status")
        
        # 10. SPECIFIC CONTENT FROM CRAWLER
        if 'desh ki awaaz' in full_text or 'india tv' in full_text:
            insights.append(f"MEDIA_POLLING: {party} featured in major TV channel opinion polls")
        
        if '28th anniversary' in full_text:
            insights.append(f"ORGANIZATIONAL_MILESTONE: {party} celebrating party foundation anniversary")
        
        if 'chief minister' in full_text and 'preferred' in full_text:
            insights.append(f"LEADERSHIP_PREFERENCE: Public opinion data on {party} leadership appeal")
        
        return insights
    
    def _detect_opposition_parties(self, text: str, party: str) -> List[str]:
        """Detect mentions of opposition parties in content"""
        
        opposition_parties = {
            'bjp': 'BJP', 'congress': 'Congress', 'aap': 'AAP', 
            'jdu': 'JDU', 'nitish': 'JDU', 'nda': 'NDA',
            'samajwadi': 'Samajwadi Party', 'sp': 'SP',
            'bsp': 'BSP', 'tmc': 'TMC', 'dmk': 'DMK',
            'janata dal': 'JDU'
        }
        
        mentioned = []
        party_lower = party.lower()
        
        for party_key, party_name in opposition_parties.items():
            if party_key in text and party_key != party_lower and party_name.lower() != party_lower:
                mentioned.append(party_name)
        
        return mentioned
    
    def _extract_fallback_from_crawler_content(self, content: str, category: str, party: str) -> str:
        """Fallback extraction method for crawler content when patterns don't match"""
        
        # Extract title lines (usually contain key information)
        lines = content.split('\n')
        title_lines = []
        
        for line in lines:
            line = line.strip()
            # Look for lines that look like news titles (after language markers)
            if (line and 
                not line.startswith('Source:') and 
                not line.startswith('---') and
                not line.startswith('[') and
                len(line) > 30 and
                len(line) < 200 and
                any(word in line.lower() for word in [party.lower(), 'election', 'political', 'bihar'])):
                title_lines.append(line)
        
        if title_lines:
            # Use the most relevant title
            key_title = title_lines[0]
            
            # Categorize based on content
            if 'poll' in key_title.lower() or 'survey' in key_title.lower():
                return f"POLLING_INTELLIGENCE: {key_title[:150]}..."
            elif 'election' in key_title.lower():
                return f"ELECTORAL_DEVELOPMENT: {key_title[:150]}..."
            elif any(word in key_title.lower() for word in ['lalu', 'tejashwi', 'rjd', party.lower()]):
                return f"PARTY_DEVELOPMENT: {key_title[:150]}..."
            elif 'bihar' in key_title.lower():
                return f"REGIONAL_INTELLIGENCE: {key_title[:150]}..."
            else:
                return f"POLITICAL_INTELLIGENCE: {key_title[:150]}..."
        
        # Try to extract meaningful sentences from content
        sentences = re.split(r'[।.!?]', content)
        meaningful_sentences = []
        
        for sentence in sentences:
            sentence = sentence.strip()
            if (len(sentence) > 50 and 
                any(keyword in sentence.lower() for keyword in [party.lower(), 'election', 'political', 'bihar']) and
                not sentence.startswith('[') and 
                not sentence.startswith('Source:')):
                meaningful_sentences.append(sentence)
        
        if meaningful_sentences:
            key_sentence = meaningful_sentences[0][:200]
            return f"STRATEGIC_CONTENT: {key_sentence}..."
        
        # Ultimate fallback
        return f"CONTENT_ANALYSIS: {category.replace('_', ' ').title()} contains rich {party} intelligence - detailed extraction required"
    
    def _clean_crawler_content(self, content: str) -> str:
        """Enhanced content cleaning for crawler format"""
        if not content:
            return ""
        
        # Remove markdown formatting
        content = re.sub(r'\*\*([^*]+)\*\*', r'\1', content)
        content = re.sub(r'\*([^*]+)\*', r'\1', content)
        
        # Remove excessive whitespace
        content = re.sub(r'\s+', ' ', content)
        content = re.sub(r'\n\s*\n', '\n\n', content)
        
        # Remove unwanted patterns but keep crawler markers for processing
        unwanted_patterns = [
            r'Intelligence collection failed[^\n]*',
            r'Limited.*intelligence.*monitoring for updates'
        ]
        
        for pattern in unwanted_patterns:
            content = re.sub(pattern, '', content, flags=re.IGNORECASE)
        
        return content.strip()
    
    def _extract_political_tags_from_content(self, content: str, category: str, party: str) -> List[str]:
        """Extract enhanced political tags"""
        tags = [category, party.lower().replace(' ', '_')]
        content_lower = content.lower()
        
        # Add specific political keywords
        for tag_category, keywords in self.political_keywords.items():
            if any(keyword in content_lower for keyword in keywords):
                tags.append(tag_category)
        
        # Add real-time specific tags
        tags.extend(['real_time', 'current_intelligence', 'crawler_data'])
        
        return list(set(tags))
    
    def _create_enhanced_searchable_text(self, category: str, content: str, 
                                       insights: str, party: str, election: str, state: str) -> str:
        """Create enhanced searchable text"""
        
        search_components = [
            f"Category: {category.replace('_', ' ')}",
            f"Party: {party}",
            f"Election: {election}",
            f"Geographic: {state or 'national'}",
            f"Strategic Intelligence: {insights}",
            f"Content Summary: {content[:300]}"
        ]
        
        # Add current date context
        current_date = datetime.now().strftime("%Y %B %d")
        search_components.append(f"Date: {current_date}")
        
        return " | ".join(search_components)
    
    def _load_static_data_sources(self, data_sources: Dict[str, str]):
        """Enhanced loading of static data sources"""
        print(f"📂 Loading {len(data_sources)} static data sources...")
        
        for source_type, file_path in data_sources.items():
            if not file_path:
                print(f"⚠️ No file path provided for {source_type}")
                continue
                
            if not os.path.exists(file_path):
                print(f"⚠️ File not found: {file_path}")
                continue
                
            print(f"   📄 Loading {source_type}: {file_path}")
            
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Process data based on type
                if source_type == "survey":
                    processed_count = self._process_survey_data(data, source_type)
                elif source_type == "party_data":
                    processed_count = self._process_party_data(data, source_type)
                else:
                    processed_count = self._process_generic_data(data, source_type)
                    
                print(f"   ✅ {source_type} loaded: {processed_count} documents created")
            except Exception as e:
                print(f"   ❌ Failed to load {source_type}: {str(e)}")
                
        print(f"📊 Static data loading complete. Total documents: {len(self.documents)}")
    
    def _process_party_data(self, data: Dict, source_type: str) -> int:
        """Process detailed party data into comprehensive RAG documents"""
        doc_count = 0
        
        if isinstance(data, dict):
            for party_entry in data.values():
                if isinstance(party_entry, dict) and 'partyName' in party_entry:
                    party_name = party_entry['partyName']
                    
                    # Create comprehensive party profile document
                    profile_doc = {
                        'question_id': f"party_profile_{party_name.lower().replace(' ', '_')}",
                        'question_text': f"Comprehensive profile for {party_name}",
                        'strategic_insight': self._extract_party_profile_insights(party_entry),
                        'searchable_text': self._create_party_searchable_text(party_entry),
                        'political_tags': ['party_data', 'historical', 'party_profile', party_name.lower().replace(' ', '_')],
                        'data_source': source_type,
                        'category': 'party_profile',
                        'party_name': party_name
                    }
                    self.documents.append(profile_doc)
                    doc_count += 1
                    
                    # Create specific documents for major elections
                    if 'majorElections' in party_entry:
                        doc_count += self._process_election_data(party_entry, party_name, source_type)
                    
                    # Create documents for key themes and strategies
                    if 'keyCampaignThemesSlogans' in party_entry:
                        doc_count += self._process_campaign_themes(party_entry, party_name, source_type)
                    
                    # Create documents for alliances
                    if 'alliances' in party_entry:
                        doc_count += self._process_alliance_data(party_entry, party_name, source_type)
        
        return doc_count
    
    def _extract_party_profile_insights(self, party_data: Dict) -> str:
        """Extract strategic insights from party profile"""
        insights = []
        party_name = party_data.get('partyName', 'Unknown Party')
        
        # Electoral performance insights
        if 'majorElections' in party_data:
            elections = party_data['majorElections']
            if 'lokSabha' in elections:
                recent_performance = list(elections['lokSabha'].values())[-1] if elections['lokSabha'] else ""
                if recent_performance:
                    insights.append(f"RECENT_PERFORMANCE: {recent_performance[:300]}...")
        
        # Leadership insights
        if 'leadershipKeyFigures' in party_data:
            leadership = party_data['leadershipKeyFigures']
            if 'national' in leadership:
                insights.append(f"LEADERSHIP_PROFILE: {leadership['national'][:150]}...")
        
        # Alliance strategy
        if 'alliances' in party_data:
            alliance_years = list(party_data['alliances'].keys())
            if alliance_years:
                insights.append(f"ALLIANCE_STRATEGY: Active in {len(alliance_years)} electoral cycles")
        
        return " | ".join(insights) if insights else f"PARTY_INTELLIGENCE: {party_name} comprehensive political profile"
    
    def _create_party_searchable_text(self, party_data: Dict) -> str:
        """Create comprehensive searchable text for party data"""
        party_name = party_data.get('partyName', 'Unknown Party')
        components = [f"Party: {party_name}"]
        
        # Add electoral history
        if 'majorElections' in party_data:
            elections = party_data['majorElections']
            for election_type, election_data in elections.items():
                if isinstance(election_data, dict):
                    for year, result in election_data.items():
                        components.append(f"{election_type} {year}: {result}")
        
        # Add campaign themes
        if 'keyCampaignThemesSlogans' in party_data:
            themes = party_data['keyCampaignThemesSlogans']
            for year, theme in themes.items():
                components.append(f"Campaign {year}: {theme}")
        
        # Add leadership
        if 'leadershipKeyFigures' in party_data:
            leadership = party_data['leadershipKeyFigures']
            components.append(f"Leadership: {json.dumps(leadership)}")
        
        # Add alliances
        if 'alliances' in party_data:
            alliances = party_data['alliances']
            components.append(f"Alliances: {json.dumps(alliances)}")
        
        return " | ".join(components)
    
    def _process_election_data(self, party_entry: Dict, party_name: str, source_type: str) -> int:
        """Process election-specific data into documents"""
        doc_count = 0
        elections = party_entry['majorElections']
        
        for election_type, election_data in elections.items():
            if isinstance(election_data, dict):
                for year, result in election_data.items():
                    doc = {
                        'question_id': f"election_{party_name.lower().replace(' ', '_')}_{election_type}_{year}",
                        'question_text': f"{party_name} {election_type} performance in {year}",
                        'strategic_insight': f"ELECTORAL_PERFORMANCE: {result[:350]}...",
                        'searchable_text': f"Party: {party_name} | Election: {election_type} {year} | Result: {result}",
                        'political_tags': ['electoral_history', election_type, year, party_name.lower().replace(' ', '_')],
                        'data_source': source_type,
                        'category': 'electoral_performance',
                        'party_name': party_name,
                        'election_year': year,
                        'election_type': election_type
                    }
                    self.documents.append(doc)
                    doc_count += 1
        
        return doc_count
    
    def _process_campaign_themes(self, party_entry: Dict, party_name: str, source_type: str) -> int:
        """Process campaign themes into documents"""
        doc_count = 0
        themes = party_entry['keyCampaignThemesSlogans']
        
        for year, theme_data in themes.items():
            doc = {
                'question_id': f"campaign_{party_name.lower().replace(' ', '_')}_{year}",
                'question_text': f"{party_name} campaign themes for {year}",
                'strategic_insight': f"CAMPAIGN_STRATEGY: {theme_data[:350]}...",
                'searchable_text': f"Party: {party_name} | Campaign {year}: {theme_data}",
                'political_tags': ['campaign_themes', year, party_name.lower().replace(' ', '_')],
                'data_source': source_type,
                'category': 'campaign_strategy',
                'party_name': party_name,
                'campaign_year': year
            }
            self.documents.append(doc)
            doc_count += 1
        
        return doc_count
    
    def _process_alliance_data(self, party_entry: Dict, party_name: str, source_type: str) -> int:
        """Process alliance data into documents"""
        doc_count = 0
        alliances = party_entry['alliances']
        
        for year, alliance_data in alliances.items():
            doc = {
                'question_id': f"alliance_{party_name.lower().replace(' ', '_')}_{year}",
                'question_text': f"{party_name} alliance strategy for {year}",
                'strategic_insight': f"ALLIANCE_STRATEGY: {alliance_data[:350]}...",
                'searchable_text': f"Party: {party_name} | Alliance {year}: {alliance_data}",
                'political_tags': ['alliance_strategy', year, party_name.lower().replace(' ', '_')],
                'data_source': source_type,
                'category': 'alliance_strategy',
                'party_name': party_name,
                'alliance_year': year
            }
            self.documents.append(doc)
            doc_count += 1
        
        return doc_count
    
    def _process_survey_data(self, data: any, source_type: str) -> int:
        """Process survey data into RAG documents"""
        doc_count = 0
        
        if isinstance(data, dict):
            for question_id, question_data in data.items():
                if isinstance(question_data, dict):
                    doc = {
                        'question_id': question_id,
                        'question_text': question_data.get('question', ''),
                        'strategic_insight': f"SURVEY_INSIGHT: {question_data.get('answer', '')[:500]}...",
                        'searchable_text': f"Survey Question: {question_data.get('question', '')} | Response: {question_data.get('answer', '')}",
                        'political_tags': ['survey', 'historical', 'voter_opinion'],
                        'data_source': source_type,
                        'category': 'survey_response'
                    }
                    self.documents.append(doc)
                    doc_count += 1
        
        return doc_count
    
    def _process_generic_data(self, data: any, source_type: str) -> int:
        """Process generic data into RAG documents"""
        doc_count = 0
        
        if isinstance(data, list):
            for i, item in enumerate(data):
                doc = {
                    'question_id': f"{source_type}_{i}",
                    'question_text': f"Data item from {source_type}",
                    'strategic_insight': f"DATA_POINT: {str(item)[:500]}...",
                    'searchable_text': str(item),
                    'political_tags': [source_type, 'historical'],
                    'data_source': source_type,
                    'category': 'generic_data'
                }
                self.documents.append(doc)
                doc_count += 1
        elif isinstance(data, dict):
            for key, value in data.items():
                doc = {
                    'question_id': f"{source_type}_{key}",
                    'question_text': f"{key} from {source_type}",
                    'strategic_insight': f"DATA_INSIGHT: {str(value)[:500]}...",
                    'searchable_text': f"{key}: {str(value)}",
                    'political_tags': [source_type, 'historical', key.lower()],
                    'data_source': source_type,
                    'category': 'generic_data'
                }
                self.documents.append(doc)
                doc_count += 1
        
        return doc_count
    
    def _setup_enhanced_database(self):
        """Setup enhanced database with crawler data tracking"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Original tables
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rag_queries (
                id INTEGER PRIMARY KEY,
                query_text TEXT,
                matching_questions TEXT,
                strategic_context TEXT,
                data_sources_used TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Enhanced crawler data tracking
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS crawler_sessions (
                id INTEGER PRIMARY KEY,
                session_id TEXT UNIQUE,
                party TEXT,
                election TEXT,
                state TEXT,
                raw_data TEXT,
                documents_created INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS crawler_analytics (
                id INTEGER PRIMARY KEY,
                total_documents INTEGER,
                crawler_documents INTEGER,
                active_sessions INTEGER,
                last_ingestion TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def _build_search_index(self):
        """Build FAISS search index for all documents"""
        
        if not self.documents:
            print("⚠️ No documents to index")
            return
        
        # Generate embeddings for all searchable texts
        texts = [doc['searchable_text'] for doc in self.documents]
        embeddings = self.encoder.encode(texts)
        
        # Store embeddings in documents
        for doc, embedding in zip(self.documents, embeddings):
            doc['embedding'] = embedding
        
        # Build FAISS index
        dimension = embeddings.shape[1]
        self.index = faiss.IndexFlatIP(dimension)
        
        # Normalize for cosine similarity
        normalized_embeddings = embeddings / np.linalg.norm(embeddings, axis=1, keepdims=True)
        self.index.add(normalized_embeddings.astype('float32'))
            
    def _rebuild_search_index(self):
        """Rebuild search index after adding new documents"""
        print("🔄 Rebuilding search index with new data...")
        self._build_search_index()
    
    def search_strategic_insights(self, query: str, top_k: int = 5, 
                                filter_source: str = None) -> List[Dict]:
        """Enhanced search that works with both static and real-time data"""
        if not self.index:
            return []
        
        # Encode query
        query_embedding = self.encoder.encode([query])
        query_embedding = query_embedding / np.linalg.norm(query_embedding)
        
        # Search with more results to allow filtering
        search_k = top_k * 3 if filter_source else top_k
        scores, indices = self.index.search(query_embedding.astype('float32'), min(search_k, len(self.documents)))
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < len(self.documents) and score > 0.25:
                doc = self.documents[idx]
                
                # Apply source filter if specified
                if filter_source and doc.get('data_source') != filter_source:
                    continue
                
                # Boost real-time data scores slightly
                if doc.get('data_source') == 'real_time_crawler':
                    score *= 1.1
                
                results.append({
                    'document': doc,
                    'relevance_score': float(score),
                    'strategic_insight': doc['strategic_insight'],
                    'question_text': doc['question_text'],
                    'political_tags': doc['political_tags'],
                    'data_source': doc.get('data_source', 'unknown'),
                    'is_realtime': doc.get('data_source') == 'real_time_crawler',
                    'timestamp': doc.get('raw_data', {}).get('timestamp', 'Historical')
                })
                
                if len(results) >= top_k:
                    break
        
        return results
    
    def search_real_time_intelligence(self, query: str, category_filter: str = None, 
                                     session_filter: str = None, top_k: int = 5) -> List[Dict]:
        """Search specifically for real-time crawler intelligence"""
        
        # Enhance query for real-time search
        enhanced_query = f"{query} real time current intelligence crawler data"
        
        # Get general search results
        all_results = self.search_strategic_insights(enhanced_query, top_k * 2)
        
        # Filter for crawler data
        crawler_results = []
        for result in all_results:
            doc = result['document']
            
            # Must be crawler data
            if doc.get('data_source') != 'real_time_crawler':
                continue
            
            # Apply category filter
            if category_filter and doc.get('category') != category_filter:
                continue
            
            # Apply session filter
            if session_filter and doc.get('session_id') != session_filter:
                continue
            
            # Boost relevance score for recent data
            freshness_boost = doc.get('freshness_score', 0.5)
            result['relevance_score'] = result['relevance_score'] * (1 + freshness_boost)
            
            # Remove embedding from document to clean up output
            if 'embedding' in result['document']:
                del result['document']['embedding']
            
            crawler_results.append(result)
            
            if len(crawler_results) >= top_k:
                break
        
        # Sort by enhanced relevance score
        crawler_results.sort(key=lambda x: x['relevance_score'], reverse=True)
        
        return crawler_results[:top_k]
    
    def generate_strategic_context_with_realtime(self, strategy_query: str, 
                                               focus_party: str = None, 
                                               include_historical: bool = True,
                                               include_realtime: bool = True) -> str:
        """Generate strategic context combining both historical and real-time intelligence"""
        
        context_parts = ["**COMPREHENSIVE STRATEGIC INTELLIGENCE:**"]
        
        # Real-time intelligence section
        if include_realtime and self.crawler_data_loaded:
            context_parts.append("\n**🔴 REAL-TIME INTELLIGENCE (Latest Crawler Data):**")
            
            realtime_insights = self.search_real_time_intelligence(strategy_query, top_k=5)
            
            if realtime_insights:
                for i, insight in enumerate(realtime_insights, 1):
                    doc = insight['document']
                    category = doc.get('category', 'unknown').replace('_', ' ').title()
                    timestamp = doc.get('raw_data', {}).get('timestamp', 'Recent')
                    strategic_finding = insight['strategic_insight']
                    relevance = insight['relevance_score']
                    
                    context_parts.append(
                        f"{i}. **{category}** (Score: {relevance:.2f}, Time: {timestamp[:10]})\n"
                        f"   Current Intelligence: {strategic_finding}\n"
                    )
            else:
                context_parts.append("• No recent real-time intelligence found for this query")
        
        # Historical intelligence section
        if include_historical:
            context_parts.append("\n**📊 HISTORICAL INTELLIGENCE (Survey & Party Data):**")
            
            # Search for historical insights (excluding crawler data)
            historical_insights = self.search_strategic_insights(strategy_query, top_k=5)
            historical_filtered = [
                insight for insight in historical_insights 
                if insight['document'].get('data_source') != 'real_time_crawler'
            ]
            
            if historical_filtered:
                for i, insight in enumerate(historical_filtered[:4], 1):
                    doc = insight['document']
                    source_type = doc.get('data_source', 'unknown').replace('_', ' ').title()
                    strategic_finding = insight['strategic_insight']
                    relevance = insight['relevance_score']
                    
                    context_parts.append(
                        f"{i}. **{source_type}** (Score: {relevance:.2f})\n"
                        f"   Historical Pattern: {strategic_finding}\n"
                    )
            else:
                context_parts.append("• Limited historical intelligence for this query")
        
        # Strategic synthesis
        context_parts.append("\n**🎯 STRATEGIC SYNTHESIS:**")
        synthesis = self._synthesize_combined_intelligence(
            realtime_insights if include_realtime else [],
            historical_filtered[:3] if include_historical else [],
            strategy_query,
            focus_party
        )
        context_parts.append(synthesis)
        
        return "\n".join(context_parts)
    
    def _synthesize_combined_intelligence(self, realtime_insights: List[Dict], 
                                        historical_insights: List[Dict],
                                        query: str, focus_party: str) -> str:
        """Synthesize real-time and historical intelligence"""
        
        synthesis_points = []
        
        # Real-time vs historical comparison
        realtime_count = len(realtime_insights)
        historical_count = len(historical_insights)
        
        synthesis_points.append(
            f"• **Intelligence Mix:** {realtime_count} real-time insights + {historical_count} historical patterns"
        )
        
        # Freshness analysis
        if realtime_insights:
            latest_timestamp = max(
                insight['document'].get('raw_data', {}).get('timestamp', '2024-01-01')
                for insight in realtime_insights
            )
            synthesis_points.append(
                f"• **Data Freshness:** Latest intelligence from {latest_timestamp[:10]}"
            )
        
        # Category coverage analysis
        if realtime_insights:
            categories = set(
                insight['document'].get('category', 'unknown')
                for insight in realtime_insights
            )
            synthesis_points.append(
                f"• **Current Coverage:** {len(categories)} intelligence categories active"
            )
        
        # Party-specific intelligence
        if focus_party and realtime_insights:
            party_specific = len([
                insight for insight in realtime_insights
                if focus_party.lower() in insight['document'].get('searchable_text', '').lower()
            ])
            synthesis_points.append(
                f"• **{focus_party} Specific:** {party_specific} targeted real-time insights"
            )
        
        # Actionability assessment
        high_relevance_count = len([
            insight for insight in realtime_insights + historical_insights
            if insight['relevance_score'] > 0.7
        ])
        synthesis_points.append(
            f"• **Actionable Intelligence:** {high_relevance_count} high-relevance insights for immediate strategy"
        )
        
        # Data reliability note
        synthesis_points.append(
            "• **Recommendation:** Prioritize real-time intelligence for current tactics, "
            "historical patterns for strategic planning"
        )
        
        return "\n".join(synthesis_points)
    
    def _store_crawler_session(self, session_id: str, crawler_data: Dict, 
                              party: str, election: str, state: str):
        """Store crawler session metadata"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT OR REPLACE INTO crawler_sessions 
                (session_id, party, election, state, raw_data, documents_created)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (session_id, party, election, state, json.dumps(crawler_data), 0))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"⚠️ Failed to store crawler session: {e}")
    
    def get_source_statistics(self) -> Dict:
        """Get comprehensive statistics about all data sources"""
        doc_counts = {}
        for doc in self.documents:
            source = doc.get('data_source', 'unknown')
            doc_counts[source] = doc_counts.get(source, 0) + 1
        
        # Count by categories for crawler data
        crawler_categories = {}
        for doc in self.documents:
            if doc.get('data_source') == 'real_time_crawler':
                category = doc.get('category', 'unknown')
                crawler_categories[category] = crawler_categories.get(category, 0) + 1
        
        return {
            'total_documents': len(self.documents),
            'by_source': doc_counts,
            'crawler_categories': crawler_categories,
            'data_sources_loaded': list(self.data_sources.keys()) + (['real_time_crawler'] if self.crawler_data_loaded else []),
            'index_built': self.index is not None,
            'crawler_data_loaded': self.crawler_data_loaded,
            'current_session': self.current_session_id
        }