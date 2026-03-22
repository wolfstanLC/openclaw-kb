"""
IntentPredictor - Predict user intent from fragments

Uses pattern matching and entity extraction to predict complete intent.
"""

import json
import re
import sqlite3
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import os


@dataclass
class IntentPrediction:
    """Intent prediction result."""
    intent: str
    confidence: float
    params: Dict[str, Any]
    pattern_matched: str
    explanation: str


class IntentPredictor:
    """
    Predicts user intent from partial or fragmented input.

    Uses pattern matching with:
    - Action verbs (send, find, create, delete)
    - Entity extraction (names, dates, file types)
    - Context patterns (time references, possessives)
    """

    # Intent patterns with regex and extraction groups
    INTENT_PATTERNS = {
        'send_to_person': {
            'pattern': r'(?:send|mail|email|发|送给?)(?:\s+(?:me|the|a|this))?\s*(?:to|给|给.*?)?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?|[\u4e00-\u9fff]+)',
            'confidence_boost': 0.1,
            'params': ['recipient']
        },
        'find_by_date': {
            'pattern': r'(?:yesterday|今天|昨天|last\s+day|前天|tomorrow|明天)',
            'confidence_boost': 0.15,
            'params': ['date']
        },
        'create_file': {
            'pattern': r'(?:create|new|make|新建|创建|写)(?:\s+(?:a|new|个))?\s*(?:file|document|文件|doc)',
            'confidence_boost': 0.1,
            'params': ['filename']
        },
        'search_content': {
            'pattern': r'(?:search|find|look\s+for|搜索|查找|找)(?:\s+(?:for|in))?\s*(.+)',
            'confidence_boost': 0.05,
            'params': ['query']
        },
        'analyze_project': {
            'pattern': r'(?:analyze|analysis|分析)(?:\s+(?:the|this|a))?\s*(project|项目)?',
            'confidence_boost': 0.1,
            'params': ['project_name']
        },
        'generate_report': {
            'pattern': r'(?:generate|make|create|produce|生成|制作)(?:\s+(?:a|an|the|个))?\s*(report|报告)',
            'confidence_boost': 0.1,
            'params': ['report_type']
        },
        'deploy_code': {
            'pattern': r'(?:deploy|push|ship|发布|部署)',
            'confidence_boost': 0.1,
            'params': ['target']
        },
        'review_code': {
            'pattern': r'(?:review|check|audit|审查|检查)(?:\s+(?:the|this|a|my))?\s*(code|pr|pull\s+request)?',
            'confidence_boost': 0.1,
            'params': ['target']
        }
    }

    # Time reference patterns
    TIME_PATTERNS = {
        'yesterday': r'(?:yesterday|前天|昨天)',
        'today': r'(?:today|今天|今日)',
        'tomorrow': r'(?:tomorrow|明天|明日)',
        'last_week': r'(?:last\s+week|上周|上个星期)',
        'next_week': r'(?:next\s+week|下周|下个星期)',
        'this_month': r'(?:this\s+month|本月|这个月)'
    }

    # Known person names (could be loaded from config)
    KNOWN_PEOPLE = [
        'Li Cheng', '李诚', '张三', '李四', '王五',
        'Alice', 'Bob', 'Charlie'
    ]

    def __init__(
        self,
        db_path: str = "~/.openclaw/.personal-kg/index.db",
        kg: 'KnowledgeGraph' = None,
        indexer: 'Indexer' = None
    ):
        self.db_path = db_path
        self.kg = kg
        self.indexer = indexer

    def predict(self, query: str) -> IntentPrediction:
        """
        Predict intent from user query.

        Args:
            query: User input (can be fragment)

        Returns:
            IntentPrediction with intent, confidence, and params
        """
        query = query.strip()
        best_intent = 'unknown'
        best_confidence = 0.0
        best_params = {}
        best_pattern = ''

        # Try each intent pattern
        for intent_name, intent_data in self.INTENT_PATTERNS.items():
            pattern = intent_data['pattern']
            match = re.search(pattern, query, re.IGNORECASE)

            if match:
                confidence = 0.5 + intent_data['confidence_boost']
                params = self._extract_params(intent_name, match, query)

                if confidence > best_confidence:
                    best_intent = intent_name
                    best_confidence = min(confidence, 0.99)
                    best_params = params
                    best_pattern = pattern

        # Boost confidence if time reference found
        for time_name, time_pattern in self.TIME_PATTERNS.items():
            if re.search(time_pattern, query, re.IGNORECASE):
                best_params['time'] = time_name
                best_confidence = min(best_confidence + 0.1, 0.99)
                break

        # Try to find person mentions
        for person in self.KNOWN_PEOPLE:
            if person in query:
                best_params['recipient'] = person
                if best_intent == 'unknown':
                    best_intent = 'send_to_person'
                    best_confidence = 0.6
                break

        # Generate explanation
        explanation = self._generate_explanation(best_intent, best_params, query)

        return IntentPrediction(
            intent=best_intent,
            confidence=best_confidence,
            params=best_params,
            pattern_matched=best_pattern,
            explanation=explanation
        )

    def _extract_params(self, intent: str, match: re.Match, query: str) -> Dict[str, Any]:
        """Extract parameters based on intent type."""
        params = {}

        if intent == 'send_to_person':
            if match.groups():
                params['recipient'] = match.group(1).strip() if match.lastindex else None
        elif intent == 'search_content':
            if match.groups():
                params['query'] = match.group(1).strip() if match.lastindex else query
        elif intent == 'find_by_date':
            params['date'] = self._extract_date(query)

        return {k: v for k, v in params.items() if v}

    def _extract_date(self, text: str) -> str:
        """Extract date from text."""
        today = datetime.now()

        if re.search(r'yesterday|昨天|前天', text, re.IGNORECASE):
            return (today - timedelta(days=1)).strftime('%Y-%m-%d')
        elif re.search(r'today|今天|今日', text, re.IGNORECASE):
            return today.strftime('%Y-%m-%d')
        elif re.search(r'tomorrow|明天|明日', text, re.IGNORECASE):
            return (today + timedelta(days=1)).strftime('%Y-%m-%d')
        else:
            return today.strftime('%Y-%m-%d')

    def _generate_explanation(
        self,
        intent: str,
        params: Dict[str, Any],
        query: str
    ) -> str:
        """Generate human-readable explanation."""
        intent_names = {
            'send_to_person': 'send_to_person',
            'find_by_date': 'find_by_date',
            'create_file': 'create_file',
            'search_content': 'search_content',
            'analyze_project': 'analyze_project',
            'generate_report': 'generate_report',
            'deploy_code': 'deploy_code',
            'review_code': 'review_code'
        }

        base = f"Pattern '{intent_names.get(intent, intent)}' detected"

        if params:
            param_str = ', '.join(f"{k}={v}" for k, v in params.items())
            base += f" → extract params: {param_str}"

        return base

    def learn(self, query: str, confirmed_intent: str, params: Dict = None):
        """
        Learn from user confirmation to improve future predictions.

        Args:
            query: Original query
            confirmed_intent: User-confirmed intent
            params: Confirmed parameters
        """
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            INSERT INTO intent_history (query, intent, confidence, params)
            VALUES (?, ?, 1.0, ?)
        """, (query, confirmed_intent, json.dumps(params or {})))
        conn.commit()
        conn.close()

    def get_suggestions(self, partial: str) -> List[str]:
        """
        Get intent suggestions based on partial input.

        Args:
            partial: Partial input

        Returns:
            List of suggested complete intents
        """
        suggestions = []

        for intent_name in self.INTENT_PATTERNS.keys():
            if partial.lower() in intent_name.lower():
                suggestions.append(intent_name)

        return suggestions[:5]
