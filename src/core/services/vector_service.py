from transformers import AutoModel, AutoTokenizer 
from models.agent_shemas import AgentState, VectorInsertQuery

import torch 

class EmbeddingModel(): 
    def __init__(self, state: AgentState): 
        model_name = "FacebookAI/xlm-roberta-base"
        self.state = state 
        self.model = AutoModel.from_pretrained(model_name)
        self.tokenizer = AutoTokenizer.from_pretrained(model_name) 

    async def tokenize_content(self, collection_name: str = "default_collection") -> list[VectorInsertQuery]: 
        texts = self.state.get("content", [])
        if not texts:
            return []

        encoded_input = self.tokenizer(
            texts, 
            padding=True, 
            truncation=True, 
            return_tensors='pt'
        )

        with torch.no_grad():
            model_output = self.model(**encoded_input)

        token_embeddings = model_output.last_hidden_state
        input_mask_expanded = encoded_input['attention_mask'].unsqueeze(-1).expand(token_embeddings.size()).float()
        sum_embeddings = torch.sum(token_embeddings * input_mask_expanded, 1)
        sum_mask = torch.clamp(input_mask_expanded.sum(1), min=1e-9)
        sentence_embeddings = (sum_embeddings / sum_mask).tolist()

        insert_queries = []
        for embedding in sentence_embeddings:
            query = VectorInsertQuery(
                topic=self.state.get("topic", ""),
                subtopic=self.state.get("subtopic", ""),
                vec_content=embedding,
                collection_name=collection_name
            )
            insert_queries.append(query)

        return insert_queries 



