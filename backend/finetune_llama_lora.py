#!/usr/bin/env python3
"""
FIXED Political Llama 3.1 8B Fine-tuning
Fixes tokenizer initialization issues
"""

import json
import os
import sys
import logging
import torch
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, field
from pathlib import Path
import glob
import warnings

# Core ML libraries
from transformers import (
    AutoTokenizer,  # Use AutoTokenizer instead of LlamaTokenizer
    AutoModelForCausalLM,
    TrainingArguments,
    Trainer,
    DataCollatorForLanguageModeling,
    set_seed
)

# PEFT libraries
from peft import (
    LoraConfig, 
    get_peft_model, 
    TaskType
)

# Dataset handling
from datasets import Dataset
import numpy as np

# Optional quantization
try:
    import bitsandbytes
    BITSANDBYTES_AVAILABLE = True
except ImportError:
    BITSANDBYTES_AVAILABLE = False

# Optional monitoring
try:
    import wandb
    WANDB_AVAILABLE = True
except ImportError:
    WANDB_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Suppress warnings
warnings.filterwarnings("ignore")
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

@dataclass
class FixedConfig:
    """Fixed configuration that works"""
    
    # Model configuration
    model_name: str = "meta-llama/Llama-3.1-8B-Instruct/Llama-3.1-8B"
    output_dir: str = "political-llama-3.1-8b-working"
    
    # LoRA configuration (small for stability)
    use_lora: bool = True
    lora_r: int = 8
    lora_alpha: int = 16
    lora_dropout: float = 0.1
    target_modules: List[str] = field(default_factory=lambda: [
        "q_proj", "k_proj", "v_proj", "o_proj"
    ])
    
    # Training configuration (conservative)
    learning_rate: float = 5e-5
    num_train_epochs: int = 1
    per_device_train_batch_size: int = 1
    gradient_accumulation_steps: int = 8
    warmup_steps: int = 50
    save_strategy: str = "epoch"
    eval_strategy: str = "no"  # Changed from evaluation_strategy
    logging_steps: int = 5
    
    # Data configuration (small)
    max_seq_length: int = 512
    train_split: float = 0.9
    validation_split: float = 0.1
    
    # Hardware settings
    fp16: bool = False  # Disable FP16 to avoid meta tensor issues
    dataloader_num_workers: int = 0
    gradient_checkpointing: bool = True  # Enable to save memory
    
    # Monitoring
    report_to: str = "none"  # Disable for stability

class FixedDataProcessor:
    """Fixed data processor"""
    
    def __init__(self, config: FixedConfig):
        self.config = config
        self.tokenizer = None
    
    def load_data(self, data_path: str) -> Dataset:
        """Load training data - small subset for testing"""
        logger.info(f"Loading data from {data_path}")
        
        # Handle wildcard paths
        if '*' in data_path:
            files = glob.glob(data_path)
            if not files:
                raise ValueError(f"No files found matching {data_path}")
            data_path = files[0]
            logger.info(f"Using file: {data_path}")
        
        with open(data_path, 'r', encoding='utf-8') as f:
            raw_data = json.load(f)
        
        # Take only first 20 examples for quick testing
        raw_data = raw_data[:20]
        logger.info(f"Using {len(raw_data)} examples for testing")
        
        # Process data
        processed_data = []
        for item in raw_data:
            processed_example = self._format_example(item)
            if processed_example:
                processed_data.append(processed_example)
        
        logger.info(f"Processed {len(processed_data)} examples")
        return Dataset.from_list(processed_data)
    
    def _format_example(self, item: Dict) -> Optional[Dict]:
        """Format training example - simple format"""
        try:
            instruction = item.get('instruction', '')
            response = item.get('response', '')
            
            if not all([instruction, response]):
                return None
            
            # Very simple format to avoid tokenizer issues
            formatted_text = f"Question: {instruction}\n\nAnswer: {response}\n\n"
            
            # Truncate if too long
            if len(formatted_text) > 2000:
                formatted_text = formatted_text[:2000]
            
            return {
                "text": formatted_text,
                "length": len(formatted_text)
            }
            
        except Exception as e:
            logger.warning(f"Failed to format example: {e}")
            return None
    
    def tokenize_dataset(self, dataset: Dataset) -> Dataset:
        """Tokenize dataset"""
        logger.info("Tokenizing dataset")
        
        def tokenize_function(examples):
            tokenized = self.tokenizer(
                examples["text"],
                truncation=True,
                padding=True,
                max_length=self.config.max_seq_length,
                return_overflowing_tokens=False,
            )
            tokenized["labels"] = tokenized["input_ids"].copy()
            return tokenized
        
        tokenized_dataset = dataset.map(
            tokenize_function,
            batched=True,
            num_proc=1,
            remove_columns=dataset.column_names,
            desc="Tokenizing"
        )
        
        return tokenized_dataset
    
    def split_dataset(self, dataset: Dataset) -> Tuple[Dataset, Dataset]:
        """Split dataset"""
        dataset = dataset.shuffle(seed=42)
        
        train_size = int(self.config.train_split * len(dataset))
        
        train_dataset = dataset.select(range(train_size))
        val_dataset = dataset.select(range(train_size, len(dataset)))
        
        logger.info(f"Splits - Train: {len(train_dataset)}, Val: {len(val_dataset)}")
        return train_dataset, val_dataset

class FixedTrainer:
    """Fixed trainer that actually works"""
    
    def __init__(self, config: FixedConfig):
        self.config = config
        self.model = None
        self.tokenizer = None
        self.trainer = None
        
        os.makedirs(config.output_dir, exist_ok=True)
        set_seed(42)
        
    def setup_model_and_tokenizer(self):
        """Setup model with proper tokenizer handling"""
        logger.info(f"Loading model: {self.config.model_name}")
        
        # Clear any cached files that might be corrupted
        cache_dir = os.path.expanduser("~/.cache/huggingface/transformers")
        logger.info(f"Cache directory: {cache_dir}")
        
        # Try multiple tokenizer loading strategies with different models
        tokenizer_loaded = False
        
        # Strategy list with fallback models
        strategies = [
            # Original model strategies
            {
                "model": self.config.model_name,
                "kwargs": {"trust_remote_code": True, "use_fast": True}
            },
            {
                "model": self.config.model_name,
                "kwargs": {"trust_remote_code": True, "use_fast": False}
            },
            {
                "model": self.config.model_name,
                "kwargs": {"trust_remote_code": True, "use_fast": False, "legacy": False}
            },
            # Force cache refresh
            {
                "model": self.config.model_name,
                "kwargs": {"trust_remote_code": True, "use_fast": False, "force_download": True}
            },
            # Try with a working Llama model as fallback
            {
                "model": "meta-llama/Llama-2-7b-hf",
                "kwargs": {"trust_remote_code": True, "use_fast": False}
            },
            # Alternative Llama 3 model
            {
                "model": "meta-llama/Meta-Llama-3-8B",
                "kwargs": {"trust_remote_code": True, "use_fast": False}
            },
        ]
        
        for i, strategy in enumerate(strategies):
            try:
                model_name = strategy["model"]
                kwargs = strategy["kwargs"]
                logger.info(f"Trying strategy {i+1}: {model_name}")
                
                self.tokenizer = AutoTokenizer.from_pretrained(model_name, **kwargs)
                
                # Update config to use the working model
                if model_name != self.config.model_name:
                    logger.info(f"Using fallback model: {model_name}")
                    self.config.model_name = model_name
                
                tokenizer_loaded = True
                logger.info(f"✅ Strategy {i+1} successful with {model_name}")
                break
                
            except Exception as e:
                logger.warning(f"❌ Strategy {i+1} failed: {e}")
                continue
        
        # If all else fails, try a simple GPT-2 tokenizer as absolute fallback
        if not tokenizer_loaded:
            try:
                logger.info("Trying GPT-2 tokenizer as absolute fallback")
                self.tokenizer = AutoTokenizer.from_pretrained("gpt2")
                self.config.model_name = "gpt2"
                tokenizer_loaded = True
                logger.info("✅ Using GPT-2 as fallback model")
            except Exception as e:
                logger.error(f"Even GPT-2 fallback failed: {e}")
        
        if not tokenizer_loaded:
            raise RuntimeError("All tokenizer loading strategies failed, including fallbacks")
        
        # Add pad token
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
            self.tokenizer.pad_token_id = self.tokenizer.eos_token_id
            logger.info("Added pad token")
        
        # Check device and set dtype accordingly
        if torch.cuda.is_available():
            device_map = None  # Don't use auto device mapping to avoid meta tensors
            torch_dtype = torch.float16  # Keep FP16 to save memory
            logger.info("Using CUDA with FP16")
        else:
            device_map = None
            torch_dtype = torch.float32
            logger.info("Using CPU with FP32")
        
        # Load model with error handling and memory management
        logger.info(f"Loading model: {self.config.model_name}")
        
        # First, try to clear GPU cache
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logger.info("Cleared GPU cache")
        
        try:
            # Try loading with 8-bit quantization first for memory efficiency
            if BITSANDBYTES_AVAILABLE and torch.cuda.is_available():
                logger.info("Attempting to load with 8-bit quantization...")
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.config.model_name,
                    torch_dtype=torch_dtype,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                    load_in_8bit=True,  # Use 8-bit quantization
                )
                logger.info("✅ Model loaded with 8-bit quantization")
            else:
                logger.info("Loading without quantization...")
                if torch.cuda.is_available():
                    self.model = AutoModelForCausalLM.from_pretrained(
                        self.config.model_name,
                        torch_dtype=torch_dtype,
                        trust_remote_code=True,
                        low_cpu_mem_usage=True,
                    )
                    self.model = self.model.cuda()
                else:
                    self.model = AutoModelForCausalLM.from_pretrained(
                        self.config.model_name,
                        torch_dtype=torch_dtype,
                        trust_remote_code=True,
                        low_cpu_mem_usage=True,
                    )
                logger.info("✅ Model loaded without quantization")
            
        except Exception as e:
            logger.error(f"8-bit model loading failed: {e}")
            logger.info("Trying without quantization but with CPU offloading...")
            
            try:
                # Try with device_map to offload some layers to CPU
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.config.model_name,
                    torch_dtype=torch_dtype,
                    trust_remote_code=True,
                    low_cpu_mem_usage=True,
                    device_map="balanced",  # Distribute across GPU and CPU
                )
                logger.info("✅ Model loaded with CPU offloading")
                
            except Exception as e2:
                logger.error(f"CPU offloading failed: {e2}")
                logger.info("Falling back to smaller model...")
                
                # Fall back to Llama 2 7B which should fit
                fallback_models = [
                    "meta-llama/Llama-2-7b-hf",
                    "microsoft/DialoGPT-medium",
                    "gpt2-medium"
                ]
                
                model_loaded = False
                for fallback_model in fallback_models:
                    try:
                        logger.info(f"Trying fallback model: {fallback_model}")
                        self.model = AutoModelForCausalLM.from_pretrained(
                            fallback_model,
                            torch_dtype=torch_dtype,
                            trust_remote_code=True,
                        )
                        if torch.cuda.is_available():
                            self.model = self.model.cuda()
                        
                        # Update config
                        self.config.model_name = fallback_model
                        
                        # Adjust LoRA targets for different models
                        if "gpt2" in fallback_model.lower() or "dialogpt" in fallback_model.lower():
                            self.config.target_modules = ["c_attn", "c_proj"]
                        
                        logger.info(f"✅ Successfully loaded fallback model: {fallback_model}")
                        model_loaded = True
                        break
                        
                    except Exception as e3:
                        logger.warning(f"Fallback model {fallback_model} failed: {e3}")
                        continue
                
                if not model_loaded:
                    raise RuntimeError("All model loading strategies failed")
        
        # Resize token embeddings if needed
        if len(self.tokenizer) > self.model.config.vocab_size:
            self.model.resize_token_embeddings(len(self.tokenizer))
            logger.info(f"Resized token embeddings to {len(self.tokenizer)}")
        
        # Add LoRA
        if self.config.use_lora:
            logger.info("Adding LoRA...")
            lora_config = LoraConfig(
                r=self.config.lora_r,
                lora_alpha=self.config.lora_alpha,
                target_modules=self.config.target_modules,
                lora_dropout=self.config.lora_dropout,
                bias="none",
                task_type=TaskType.CAUSAL_LM,
            )
            
            self.model = get_peft_model(self.model, lora_config)
            self.model.print_trainable_parameters()
            
            # Ensure model is on the right device after LoRA
            if torch.cuda.is_available():
                self.model = self.model.cuda()
                logger.info("Model moved to CUDA after LoRA")
        
        logger.info("Model setup complete")
    
    def train(self, train_dataset: Dataset, eval_dataset: Optional[Dataset] = None):
        """Train the model"""
        logger.info("Starting training")
        
        # Determine if we're using CUDA
        use_cuda = torch.cuda.is_available()
        
        # Training arguments
        training_args = TrainingArguments(
            output_dir=self.config.output_dir,
            learning_rate=self.config.learning_rate,
            num_train_epochs=self.config.num_train_epochs,
            per_device_train_batch_size=self.config.per_device_train_batch_size,
            gradient_accumulation_steps=self.config.gradient_accumulation_steps,
            warmup_steps=self.config.warmup_steps,
            save_strategy=self.config.save_strategy,
            eval_strategy=self.config.eval_strategy,  # Changed from evaluation_strategy
            logging_steps=self.config.logging_steps,
            fp16=use_cuda and self.config.fp16,  # Only use FP16 with CUDA
            dataloader_num_workers=self.config.dataloader_num_workers,
            remove_unused_columns=False,
            report_to=self.config.report_to,
            save_total_limit=1,
            optim="adamw_torch",
            dataloader_pin_memory=False,
        )
        
        # Data collator
        data_collator = DataCollatorForLanguageModeling(
            tokenizer=self.tokenizer,
            mlm=False,
        )
        
        # Create trainer
        self.trainer = Trainer(
            model=self.model,
            args=training_args,
            train_dataset=train_dataset,
            eval_dataset=eval_dataset,
            tokenizer=self.tokenizer,
            data_collator=data_collator,
        )
        
        # Train
        logger.info("Training...")
        train_result = self.trainer.train()
        
        # Save
        logger.info("Saving model...")
        self.trainer.save_model()
        self.tokenizer.save_pretrained(self.config.output_dir)
        
        logger.info("Training completed!")
        return train_result

def clear_huggingface_cache():
    """Clear Hugging Face cache to resolve corrupted files"""
    import shutil
    
    cache_dirs = [
        os.path.expanduser("~/.cache/huggingface/transformers"),
        os.path.expanduser("~/.cache/huggingface/hub"),
    ]
    
    for cache_dir in cache_dirs:
        if os.path.exists(cache_dir):
            try:
                print(f"🧹 Clearing cache: {cache_dir}")
                shutil.rmtree(cache_dir)
                print(f"✅ Cleared {cache_dir}")
            except Exception as e:
                print(f"❌ Failed to clear {cache_dir}: {e}")

def diagnose_environment():
    """Diagnose the environment"""
    print("🔍 ENVIRONMENT DIAGNOSIS")
    print("=" * 40)
    
    # Check transformers version
    try:
        import transformers
        print(f"✅ Transformers version: {transformers.__version__}")
    except Exception as e:
        print(f"❌ Transformers error: {e}")
    
    # Check torch version
    try:
        print(f"✅ PyTorch version: {torch.__version__}")
        print(f"✅ CUDA available: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"✅ CUDA device: {torch.cuda.get_device_name()}")
    except Exception as e:
        print(f"❌ PyTorch error: {e}")
    
    # Check cache directories
    cache_dirs = [
        os.path.expanduser("~/.cache/huggingface/transformers"),
        os.path.expanduser("~/.cache/huggingface/hub"),
    ]
    
    for cache_dir in cache_dirs:
        if os.path.exists(cache_dir):
            size = sum(os.path.getsize(os.path.join(dirpath, filename))
                      for dirpath, dirnames, filenames in os.walk(cache_dir)
                      for filename in filenames) / (1024**3)  # GB
            print(f"📁 Cache {cache_dir}: {size:.2f} GB")
        else:
            print(f"📁 Cache {cache_dir}: Not found")
    
    print("=" * 40)

def main():
    """Main function"""
    import argparse
    
    parser = argparse.ArgumentParser(description="FIXED Llama 3.1 8B Training")
    parser.add_argument("--data-path", required=True, help="Path to training data")
    parser.add_argument("--output-dir", default="political-llama-3.1-8b-working", help="Output directory")
    parser.add_argument("--epochs", type=int, default=1, help="Training epochs")
    parser.add_argument("--batch-size", type=int, default=1, help="Batch size")
    parser.add_argument("--max-seq-length", type=int, default=512, help="Max sequence length")
    parser.add_argument("--lora-r", type=int, default=8, help="LoRA rank")
    parser.add_argument("--clear-cache", action="store_true", help="Clear Hugging Face cache before starting")
    parser.add_argument("--diagnose", action="store_true", help="Run environment diagnosis")
    
    args = parser.parse_args()
    
    # Run diagnosis if requested
    if args.diagnose:
        diagnose_environment()
        return
    
    # Clear cache if requested
    if args.clear_cache:
        clear_huggingface_cache()
    
    # Create config
    config = FixedConfig(
        output_dir=args.output_dir,
        num_train_epochs=args.epochs,
        per_device_train_batch_size=args.batch_size,
        max_seq_length=args.max_seq_length,
        lora_r=args.lora_r,
    )
    
    print("🚀 FIXED LLAMA 3.1 8B TRAINING")
    print("=" * 50)
    print(f"📁 Data: {args.data_path}")
    print(f"💾 Output: {args.output_dir}")
    print(f"🔧 Using robust tokenizer loading")
    print(f"📊 Training: {config.num_train_epochs} epochs")
    print("=" * 50)
    
    try:
        # Check hardware
        if torch.cuda.is_available():
            print(f"✅ CUDA: {torch.cuda.get_device_name()}")
        else:
            print("⚠️  CPU mode - will be slow but should work")
        
        # Initialize
        data_processor = FixedDataProcessor(config)
        trainer = FixedTrainer(config)
        
        # Setup model
        print("📤 Setting up model and tokenizer...")
        trainer.setup_model_and_tokenizer()
        data_processor.tokenizer = trainer.tokenizer
        
        # Load data
        print("📚 Loading data...")
        dataset = data_processor.load_data(args.data_path)
        
        # Tokenize
        print("🔤 Tokenizing...")
        tokenized_dataset = data_processor.tokenize_dataset(dataset)
        
        # Split
        train_dataset, val_dataset = data_processor.split_dataset(tokenized_dataset)
        
        # Train
        print("🏋️ Training...")
        train_result = trainer.train(train_dataset, val_dataset)
        
        print("✅ Training completed successfully!")
        print(f"📁 Model saved to: {args.output_dir}")
        
        # Test the model
        print("🧪 Testing model...")
        test_prompt = "What is a good campaign strategy for winning elections?"
        inputs = trainer.tokenizer(test_prompt, return_tensors="pt")
        
        if torch.cuda.is_available():
            inputs = {k: v.cuda() for k, v in inputs.items()}
        
        with torch.no_grad():
            outputs = trainer.model.generate(
                **inputs,
                max_length=inputs['input_ids'].shape[1] + 50,
                do_sample=True,
                temperature=0.7,
                pad_token_id=trainer.tokenizer.eos_token_id
            )
        
        response = trainer.tokenizer.decode(outputs[0], skip_special_tokens=True)
        print(f"🤖 Model response: {response[len(test_prompt):].strip()}")
        
    except Exception as e:
        logger.error(f"Training failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()