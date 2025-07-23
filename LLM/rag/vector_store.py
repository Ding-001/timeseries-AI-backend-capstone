"""
RAG 向量存储系统
专门为 IAQ 洞察生成优化的知识检索系统
"""

import asyncio
import json
import os
from typing import Dict, List, Optional, Tuple, Any
from pathlib import Path
import chromadb
from chromadb.config import Settings as ChromaSettings
from sentence_transformers import SentenceTransformer
import hashlib
from datetime import datetime

from app.config import settings

class IAQKnowledgeVectorStore:
    """
    IAQ 专用向量知识库
    针对洞察生成优化的多层检索架构
    """
    
    def __init__(self, persist_path: str = None):
        self.persist_path = persist_path or str(settings.rag_data_dir / "chromadb")
        
        # 初始化 ChromaDB 客户端
        self.client = chromadb.PersistentClient(
            path=self.persist_path,
            settings=ChromaSettings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # 初始化嵌入模型
        self.embedder = SentenceTransformer(settings.embedding_model)
        
        # 创建分层集合
        self.collections = self._initialize_collections()
        
        # 加载惊喜模式库
        self.surprise_patterns = self._load_surprise_patterns()
    
    def _initialize_collections(self) -> Dict[str, chromadb.Collection]:
        """初始化分层知识集合"""
        collections = {}
        
        collection_configs = {
            "standards": {
                "name": "iaq_standards",
                "description": "Building standards and regulations",
                "metadata": {"type": "authoritative", "priority": "high"}
            },
            "research": {
                "name": "iaq_research", 
                "description": "Scientific research and studies",
                "metadata": {"type": "evidence", "priority": "high"}
            },
            "case_studies": {
                "name": "iaq_cases",
                "description": "Real-world case studies and examples", 
                "metadata": {"type": "practical", "priority": "very_high"}
            },
            "surprise_patterns": {
                "name": "surprise_patterns",
                "description": "Counterintuitive insights and surprising correlations",
                "metadata": {"type": "insight", "priority": "very_high"}
            },
            "business_intelligence": {
                "name": "business_intel",
                "description": "Business impact analysis and economics",
                "metadata": {"type": "commercial", "priority": "medium"}
            },
            "australian_context": {
                "name": "australian_context",
                "description": "Australia-specific building knowledge",
                "metadata": {"type": "regional", "priority": "high"}
            }
        }
        
        for key, config in collection_configs.items():
            try:
                collections[key] = self.client.get_or_create_collection(
                    name=config["name"],
                    metadata=config["metadata"]
                )
            except Exception as e:
                print(f"Error creating collection {key}: {e}")
                # 如果获取失败，尝试创建新的
                collections[key] = self.client.create_collection(
                    name=f"{config['name']}_{datetime.now().strftime('%Y%m%d')}",
                    metadata=config["metadata"]
                )
        
        return collections
    
    async def add_knowledge_document(
        self, 
        content: str, 
        metadata: Dict[str, Any], 
        collection_name: str,
        chunk_size: int = 512,
        chunk_overlap: int = 50
    ) -> bool:
        """
        添加知识文档到向量数据库
        
        Args:
            content: 文档内容
            metadata: 文档元数据
            collection_name: 集合名称
            chunk_size: 分块大小
            chunk_overlap: 重叠大小
        """
        try:
            if collection_name not in self.collections:
                raise ValueError(f"Collection {collection_name} not found")
            
            collection = self.collections[collection_name]
            
            # 文档分块
            chunks = self._chunk_document(content, chunk_size, chunk_overlap)
            
            # 生成文档ID
            doc_id = metadata.get('doc_id') or self._generate_doc_id(content, metadata)
            
            # 批量添加chunks
            ids = []
            embeddings = []
            documents = []
            metadatas = []
            
            for i, chunk in enumerate(chunks):
                chunk_id = f"{doc_id}_chunk_{i}"
                
                # 生成嵌入
                embedding = self.embedder.encode(chunk).tolist()
                
                # 增强元数据
                chunk_metadata = {
                    **metadata,
                    "chunk_id": i,
                    "chunk_count": len(chunks),
                    "doc_id": doc_id,
                    "content_type": self._classify_content_type(chunk),
                    "insight_potential": self._assess_insight_potential(chunk),
                    "added_date": datetime.now().isoformat()
                }
                
                ids.append(chunk_id)
                embeddings.append(embedding)
                documents.append(chunk)
                metadatas.append(chunk_metadata)
            
            # 批量添加到集合
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
            
            return True
            
        except Exception as e:
            print(f"Error adding document to {collection_name}: {e}")
            return False
    
    async def retrieve_insight_knowledge(
        self, 
        query: str, 
        context: Dict[str, Any],
        top_k: int = 8,
        min_score: float = 0.6
    ) -> List[Dict[str, Any]]:
        """
        智能检索相关知识用于洞察生成
        
        Args:
            query: 查询文本
            context: 上下文信息（数据模式、建筑类型等）
            top_k: 返回结果数量
            min_score: 最小相关性分数
        """
        try:
            # 1. 分析查询意图
            query_intent = self._analyze_query_intent(query, context)
            
            # 2. 计算集合权重
            collection_weights = self._calculate_collection_weights(query_intent, context)
            
            # 3. 多集合检索
            all_results = []
            
            for collection_name, weight in collection_weights.items():
                if weight > 0 and collection_name in self.collections:
                    collection_results = await self._query_collection(
                        collection_name, query, max(1, int(top_k * weight))
                    )
                    
                    # 为结果添加权重信息
                    for result in collection_results:
                        result['collection_weight'] = weight
                        result['collection_name'] = collection_name
                        all_results.append(result)
            
            # 4. 重新排序和多样性筛选
            ranked_results = self._rerank_and_diversify(all_results, query_intent, top_k)
            
            # 5. 过滤低分结果
            filtered_results = [r for r in ranked_results if r['relevance_score'] >= min_score]
            
            return filtered_results[:top_k]
            
        except Exception as e:
            print(f"Error retrieving knowledge: {e}")
            return []
    
    async def add_surprise_pattern(
        self, 
        pattern_data: Dict[str, Any]
    ) -> bool:
        """添加惊喜模式到知识库"""
        try:
            content = f"""
            Pattern: {pattern_data['pattern_name']}
            
            Description: {pattern_data['description']}
            
            Mechanism: {pattern_data['mechanism']}
            
            Surprise Factor: {pattern_data['surprise_factor']}
            
            Evidence: {json.dumps(pattern_data.get('evidence', []))}
            
            Business Impact: {json.dumps(pattern_data.get('business_impact', {}))}
            
            Examples: {json.dumps(pattern_data.get('examples', []))}
            """
            
            metadata = {
                "doc_id": f"surprise_{pattern_data['pattern_name']}",
                "pattern_type": pattern_data.get('pattern_type', 'unknown'),
                "surprise_level": pattern_data.get('surprise_factor', 'medium'),
                "domain": pattern_data.get('domain', 'iaq'),
                "reliability": pattern_data.get('reliability', 0.5),
                "source": "generated_pattern"
            }
            
            return await self.add_knowledge_document(
                content=content,
                metadata=metadata,
                collection_name="surprise_patterns"
            )
            
        except Exception as e:
            print(f"Error adding surprise pattern: {e}")
            return False
    
    def _chunk_document(
        self, 
        content: str, 
        chunk_size: int = 512, 
        chunk_overlap: int = 50
    ) -> List[str]:
        """智能文档分块"""
        if len(content) <= chunk_size:
            return [content]
        
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + chunk_size
            
            # 尝试在句子边界分割
            if end < len(content):
                # 寻找最近的句号、换行或段落分隔
                for delimiter in ['\n\n', '\n', '. ', '。']:
                    last_delim = content.rfind(delimiter, start, end)
                    if last_delim > start:
                        end = last_delim + len(delimiter)
                        break
            
            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - chunk_overlap
        
        return chunks
    
    def _classify_content_type(self, content: str) -> str:
        """分类内容类型"""
        content_lower = content.lower()
        
        if any(word in content_lower for word in ['standard', 'regulation', 'code', 'requirement']):
            return 'regulatory'
        elif any(word in content_lower for word in ['study', 'research', 'analysis', 'correlation']):
            return 'research'
        elif any(word in content_lower for word in ['case', 'example', 'building', 'project']):
            return 'case_study'
        elif any(word in content_lower for word in ['surprising', 'unexpected', 'paradox', 'mystery']):
            return 'insight_pattern'
        elif any(word in content_lower for word in ['cost', 'savings', 'roi', 'business']):
            return 'business'
        else:
            return 'general'
    
    def _assess_insight_potential(self, content: str) -> float:
        """评估内容的洞察潜力"""
        insight_keywords = [
            'surprising', 'unexpected', 'paradox', 'counterintuitive', 
            'hidden', 'correlation', 'pattern', 'anomaly', 'mystery',
            'reveals', 'suggests', 'indicates', 'implies'
        ]
        
        content_lower = content.lower()
        score = 0
        
        for keyword in insight_keywords:
            if keyword in content_lower:
                score += 0.1
        
        # 额外加分项
        if 'business impact' in content_lower:
            score += 0.2
        if any(num in content for num in ['%', '$', 'AUD', 'cost']):
            score += 0.1
        if len(content.split()) > 100:  # 长内容通常包含更多洞察
            score += 0.1
        
        return min(score, 1.0)
    
    def _analyze_query_intent(self, query: str, context: Dict[str, Any]) -> Dict[str, float]:
        """分析查询意图"""
        intents = {
            "diagnostic": 0.0,
            "optimization": 0.0, 
            "prediction": 0.0,
            "compliance": 0.0,
            "business": 0.0,
            "insight_discovery": 0.0
        }
        
        query_lower = query.lower()
        
        # 诊断意图
        diagnostic_keywords = ['problem', 'issue', 'fault', 'abnormal', 'error', 'failure']
        intents["diagnostic"] = sum(1 for kw in diagnostic_keywords if kw in query_lower) / len(diagnostic_keywords)
        
        # 优化意图
        optimization_keywords = ['optimize', 'improve', 'enhance', 'reduce', 'efficiency', 'performance']
        intents["optimization"] = sum(1 for kw in optimization_keywords if kw in query_lower) / len(optimization_keywords)
        
        # 预测意图
        prediction_keywords = ['predict', 'forecast', 'future', 'trend', 'expected', 'will']
        intents["prediction"] = sum(1 for kw in prediction_keywords if kw in query_lower) / len(prediction_keywords)
        
        # 合规意图
        compliance_keywords = ['standard', 'regulation', 'code', 'compliance', 'requirement', 'audit']
        intents["compliance"] = sum(1 for kw in compliance_keywords if kw in query_lower) / len(compliance_keywords)
        
        # 商业意图
        business_keywords = ['cost', 'saving', 'roi', 'investment', 'budget', 'profit', 'value']
        intents["business"] = sum(1 for kw in business_keywords if kw in query_lower) / len(business_keywords)
        
        # 洞察发现意图
        insight_keywords = ['insight', 'pattern', 'correlation', 'relationship', 'why', 'surprising']
        intents["insight_discovery"] = sum(1 for kw in insight_keywords if kw in query_lower) / len(insight_keywords)
        
        # 根据上下文调整
        if context.get("has_anomaly"):
            intents["diagnostic"] *= 1.5
            intents["insight_discovery"] *= 1.3
        
        if context.get("business_focus"):
            intents["business"] *= 1.4
            
        return intents
    
    def _calculate_collection_weights(
        self, 
        query_intent: Dict[str, float], 
        context: Dict[str, Any]
    ) -> Dict[str, float]:
        """根据查询意图计算集合权重"""
        base_weights = {
            "standards": 0.15,
            "research": 0.20,
            "case_studies": 0.25,
            "surprise_patterns": 0.25,
            "business_intelligence": 0.10,
            "australian_context": 0.05
        }
        
        # 根据意图调整权重
        if query_intent.get("compliance", 0) > 0.3:
            base_weights["standards"] = 0.35
            base_weights["australian_context"] = 0.15
        
        if query_intent.get("business", 0) > 0.3:
            base_weights["business_intelligence"] = 0.30
            base_weights["case_studies"] = 0.35
        
        if query_intent.get("insight_discovery", 0) > 0.3:
            base_weights["surprise_patterns"] = 0.40
            base_weights["case_studies"] = 0.30
        
        if query_intent.get("diagnostic", 0) > 0.3:
            base_weights["case_studies"] = 0.40
            base_weights["research"] = 0.30
        
        # 澳洲上下文加权
        if context.get("australian_building", True):
            base_weights["australian_context"] = min(base_weights["australian_context"] * 2, 0.2)
        
        return base_weights
    
    async def _query_collection(
        self, 
        collection_name: str, 
        query: str, 
        n_results: int
    ) -> List[Dict[str, Any]]:
        """查询单个集合"""
        try:
            collection = self.collections[collection_name]
            
            results = collection.query(
                query_texts=[query],
                n_results=n_results,
                include=["documents", "metadatas", "distances"]
            )
            
            formatted_results = []
            
            if results["documents"] and results["documents"][0]:
                for i in range(len(results["documents"][0])):
                    formatted_results.append({
                        "content": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i],
                        "relevance_score": 1 - results["distances"][0][i],  # 转换距离为相关性分数
                        "source_collection": collection_name
                    })
            
            return formatted_results
            
        except Exception as e:
            print(f"Error querying collection {collection_name}: {e}")
            return []
    
    def _rerank_and_diversify(
        self, 
        results: List[Dict[str, Any]], 
        query_intent: Dict[str, float],
        top_k: int
    ) -> List[Dict[str, Any]]:
        """重新排序并确保结果多样性"""
        # 计算综合分数
        for result in results:
            base_score = result['relevance_score']
            collection_weight = result.get('collection_weight', 0.1)
            insight_potential = result['metadata'].get('insight_potential', 0.5)
            
            # 综合评分
            final_score = (
                base_score * 0.5 +  # 相关性
                collection_weight * 0.3 +  # 集合权重
                insight_potential * 0.2  # 洞察潜力
            )
            
            result['final_score'] = final_score
        
        # 按分数排序
        results.sort(key=lambda x: x['final_score'], reverse=True)
        
        # 多样性筛选：确保不同类型的内容都被包含
        diversified_results = []
        content_types_seen = set()
        
        for result in results:
            content_type = result['metadata'].get('content_type', 'general')
            
            # 如果是新类型或者分数很高，则包含
            if content_type not in content_types_seen or result['final_score'] > 0.8:
                diversified_results.append(result)
                content_types_seen.add(content_type)
                
                if len(diversified_results) >= top_k:
                    break
        
        # 如果多样性筛选结果不足，用高分结果补充
        if len(diversified_results) < top_k:
            for result in results:
                if result not in diversified_results:
                    diversified_results.append(result)
                    if len(diversified_results) >= top_k:
                        break
        
        return diversified_results
    
    def _generate_doc_id(self, content: str, metadata: Dict[str, Any]) -> str:
        """生成文档ID"""
        content_hash = hashlib.md5(content.encode()).hexdigest()[:8]
        timestamp = datetime.now().strftime("%Y%m%d")
        source = metadata.get('source', 'unknown')
        return f"{source}_{timestamp}_{content_hash}"
    
    def _load_surprise_patterns(self) -> Dict[str, Any]:
        """加载惊喜模式库"""
        # 这里可以从文件加载预定义的惊喜模式
        return {
            "temporal_paradoxes": [],
            "correlation_mysteries": [],
            "behavioral_insights": [],
            "equipment_stories": [],
            "economic_revelations": []
        }
    
    async def get_collection_stats(self) -> Dict[str, Dict[str, Any]]:
        """获取集合统计信息"""
        stats = {}
        
        for name, collection in self.collections.items():
            try:
                count = collection.count()
                stats[name] = {
                    "document_count": count,
                    "collection_name": collection.name,
                    "metadata": collection.metadata
                }
            except Exception as e:
                stats[name] = {"error": str(e)}
        
        return stats
    
    async def search_similar_patterns(
        self, 
        pattern_description: str, 
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """搜索相似的惊喜模式"""
        return await self._query_collection("surprise_patterns", pattern_description, top_k)