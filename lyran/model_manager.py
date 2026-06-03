import os
import threading
from pathlib import Path
from transformers import GPT2LMHeadModel, GPT2TokenizerFast
import torch

# 🔥 FORCE OFFLINE MODE
os.environ["TRANSFORMERS_OFFLINE"] = "1"


class ModelManager:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.model = None
            self.tokenizer = None
            self.model_path = None
            self.device = None
            self.initialized = True

    # =============================
    # LOAD MODEL
    # =============================
    def load_model(self):
        if self.model is None:
            with self._lock:
                if self.model is None:
                    try:
                        from django.conf import settings
                        self.model_path = Path(settings.BASE_DIR) / 'model'

                        print("\n=== LOADING GPT-2 MODEL ===")
                        print(f"Model path: {self.model_path}")

                        if not self.model_path.exists():
                            raise FileNotFoundError(f"Model directory not found at {self.model_path}")

                        required_files = [
                            'config.json',
                            'model.safetensors',
                            'tokenizer.json',
                            'tokenizer_config.json'
                        ]

                        for file in required_files:
                            if not (self.model_path / file).exists():
                                raise FileNotFoundError(f"Missing required file: {file}")

                        # Device
                        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
                        print(f"Using device: {self.device}")

                        # Tokenizer
                        self.tokenizer = GPT2TokenizerFast.from_pretrained(
                            str(self.model_path),
                            local_files_only=True
                        )
                        self.tokenizer.pad_token = self.tokenizer.eos_token

                        # Model
                        self.model = GPT2LMHeadModel.from_pretrained(
                            str(self.model_path),
                            local_files_only=True,
                            torch_dtype=torch.float32
                        )

                        self.model.to(self.device)
                        self.model.eval()

                        print("✅ MODEL LOADED SUCCESSFULLY\n")

                    except Exception as e:
                        print(f"\n❌ MODEL LOAD FAILED: {str(e)}")
                        raise e

    # =============================
    # GENERATION (FIXED)
    # =============================
    def generate_text(self, prompt, max_new_tokens=120, temperature=0.6):
        if self.model is None:
            self.load_model()

        try:

            inputs = self.tokenizer(
                prompt,
                return_tensors="pt",
                truncation=True,
                max_length=256
            )

            input_ids = inputs["input_ids"].to(self.device)
            attention_mask = inputs["attention_mask"].to(self.device)

            with torch.no_grad():
                outputs = self.model.generate(
                    input_ids=input_ids,
                    attention_mask=attention_mask,

                    # LENGTH CONTROL
                    max_new_tokens=max_new_tokens,
                    min_new_tokens=30,

                    # STABLE SAMPLING
                    temperature=temperature,
                    top_k=50,
                    top_p=0.9,
                    do_sample=True,

                    # REPETITION CONTROL
                    repetition_penalty=1.25,
                    no_repeat_ngram_size=3,

                    # TOKENS
                    pad_token_id=self.tokenizer.eos_token_id,
                    eos_token_id=self.tokenizer.eos_token_id,
                )

            # REMOVE PROMPT
            generated_tokens = outputs[0][input_ids.shape[-1]:]

            text = self.tokenizer.decode(
                generated_tokens,
                skip_special_tokens=True
            ).strip()

            # 🔥 CLEAN OUTPUT
            text = text.split("<eos>")[0]

            if "." in text:
                text = text[:text.rfind(".") + 1]

            return text.strip()

        except Exception as e:
            import traceback
            traceback.print_exc()
            return f"[ERROR]: {str(e)}"
    # =============================
    # INFO
    # =============================
    def get_model_info(self):
        if self.model is None:
            return {"status": "not_loaded"}

        return {
            "status": "loaded",
            "device": str(self.device),
            "model_type": "GPT-2",
            "parameters": sum(p.numel() for p in self.model.parameters()),
            "model_path": str(self.model_path)
        }

    # =============================
    # PROMPT BUILDER
    # =============================
    def build_review_prompt(self, movie_title, movie_description="", sentiment="default"):
        """
        Build enhanced prompt with movie name, description, and sentiment
        """
        # Base prompt structure
        prompt = f"Write a movie review for '{movie_title}'."
        
        # Add description if provided
        if movie_description:
            prompt += f"\n\nMovie description: {movie_description}"
        
        # Add sentiment instruction
        if sentiment == "positive":
            prompt += "\n\nWrite a POSITIVE review that highlights the strengths, great performances, and enjoyable aspects of this film. Focus on what makes it worth watching."
        elif sentiment == "negative":
            prompt += "\n\nWrite a NEGATIVE review that critiques the weaknesses, poor performances, and disappointing aspects of this film. Focus on what makes it not worth watching."
        
        prompt += "\n\nInclude analysis of plot, acting, cinematography, direction, and overall impact. Provide specific examples and a final recommendation."
        prompt += "\n\nReview:"
        
        return prompt

    # =============================
    # FORMAT OUTPUT
    # =============================
    def format_review_output(self, movie_title, review_text):
        return f"Review of {movie_title}\n\n{review_text}"

    def get_max_tokens(self, length):
        return 120


# GLOBAL INSTANCE
model_manager = ModelManager()

print("Initializing AI model...")
try:
    model_manager.load_model()
    print("AI model loaded successfully!")
except Exception as e:
    print(f"Failed to load AI model: {e}")
    print("Model will load on first request.")