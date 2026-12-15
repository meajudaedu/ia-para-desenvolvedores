"""Receita: SFT com LoRA num modelo generativo pequeno (TRL).

Revisada, não executada neste repositório: pede GPU.
uv run --with trl --with datasets python receitas/sft_generativo.py
"""
from datasets import load_dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

dados = load_dataset("json", data_files={
    "train": "receitas/respostas-treino.jsonl",
    "test": "receitas/respostas-validacao.jsonl"})

treino = SFTTrainer(
    model="Qwen/Qwen3-0.6B",
    train_dataset=dados["train"],
    eval_dataset=dados["test"],
    args=SFTConfig(output_dir="saida/sft", learning_rate=1e-4,
                   num_train_epochs=3, eval_strategy="epoch"),
    peft_config=LoraConfig(r=16, lora_alpha=32,
                           target_modules="all-linear"),
)
treino.train()
treino.save_model("saida/sft/adaptador")
