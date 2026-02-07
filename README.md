# RISC-V Architectural Parameter Extraction with Multi-Model Benchmark

> Linux Foundation RISC-V LFX Mentorship Coding Challenge Submission
> Date: February 7, 2026

## 📖 Overview

This submission provides a **complete solution** for AI-assisted extraction of architectural parameters from RISC-V ISA specifications, featuring:

1. **Advanced Prompt Engineering** – Chain-of-Thought, Few-Shot Learning, Self-Consistency
2. **Production-Ready Code** – Test 18 free LLM models (GroqCloud + OpenRouter)
3. **Comprehensive Benchmark** – Precision/Recall/F1 scoring on 6 real specification snippets
4. **Full Documentation** – Methodology, best practices, usage guides

## 🚀 Quick Start

### Run the 18-Model Benchmark

```bash
cd Code
pip install -r requirements.txt

# Configure API keys (free tiers available)
cp .env.example .env
# Edit .env with keys from:
#   - https://console.groq.com/keys
#   - https://openrouter.ai/keys

# Test all GroqCloud models (11 models)
python main.py --provider groq

# Or test a single model
python main.py --model llama-3.3-70b-versatile

# View available models
python main.py --list
```

Results saved to `results/` as JSON (full detail) and YAML (leaderboard).

## 📊 Benchmark Results

Tested **18 free models** on 6 RISC-V specification snippets:

| Model                       | Provider  | F1 Score  | Latency |
| --------------------------- | --------- | --------- | ------- |
| **Llama 3.3 70B Versatile** | GroqCloud | **0.833** | 6.6s    |
| OpenAI GPT OSS 120B         | GroqCloud | 0.833     | 15.6s   |
| Llama 4 Maverick 17B        | GroqCloud | 0.833     | 6.8s    |
| Moonshot AI Kimi K2         | GroqCloud | 0.833     | 8.4s    |
| Llama 3.1 8B Instant        | GroqCloud | 0.800     | 5.6s    |

**Key Finding:** The prompt generalizes well—7 different model families achieved F1 ≥ 0.800.

## 📁 Repository Structure

```
.
├── README.md                        # This file
├── SUBMISSION_CHECKLIST.md          # Submission guide
│
├── docs/                            # Core documentation
│   ├── README.md                    # Comprehensive solution overview
│   ├── extraction_prompt.md         # The prompt (with examples)
│   ├── SKILL.md                     # Methodology & best practices
│   ├── AGENT.md                     # Production agent workflow
│   ├── SUBMISSION.md                # Challenge details
│   ├── extracted_parameters.yaml    # Sample results
│   └── requirements.txt
│
└── Code/                            # Working implementation
    ├── README.md                    # Benchmark documentation
    ├── main.py                      # CLI entry point
    ├── config.py                    # 18 model definitions
    ├── api_client.py                # Unified HTTP client
    ├── prompt.py                    # System prompt + test snippets
    ├── runner.py                    # Scoring engine
    ├── requirements.txt
    ├── .env.example                 # API key template
    └── results/                     # Benchmark outputs
        ├── benchmark_*.json
        └── leaderboard_*.yaml
```

## 🎯 What's Included

### 1. Methodology Documentation (docs/)

- **Prompt Engineering Techniques**: Chain-of-Thought, Few-Shot ICL, Self-Consistency
- **Hallucination Prevention**: Explicit negative examples, textual grounding
- **Multi-Model Strategy**: Ensemble voting for confidence scoring
- **YAML Schema**: Complete output format specification

### 2. Working Implementation (Code/)

- **18 Model Configurations**: GroqCloud (11) + OpenRouter (7)
- **Unified API Client**: OpenAI-compatible endpoints for both providers
- **Automated Scoring**: Precision, Recall, F1 per snippet
- **CLI with Leaderboard**: Ranked results exported to JSON/YAML

### 3. Benchmark Results

- **6 Test Snippets**: From real RISC-V Privileged Specification
- **Ground Truth Validation**: Expected parameters for each snippet
- **Performance Metrics**: F1 scores ranging 0.000–0.833 across models
- **Common Failure Modes**: Configuration-dependent parameter naming

## 📚 Documentation Highlights

**Start here:** [`docs/README.md`](docs/README.md)

**Key sections:**

- Prompt engineering techniques (CoT, Few-Shot, Self-Refinement)
- Hallucination prevention strategies
- YAML output schema
- Integration with RISC-V UDB

**Benchmark guide:** [`Code/README.md`](Code/README.md)

**Submission guide:** [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md)

## 🔬 Technical Approach

### Parameter Extraction Pipeline

1. **Load Specification** → Split into sections (4K-8K token chunks)
2. **Multi-Model Extraction** → Test 18 models in parallel
3. **Parse & Score** → Extract YAML, compare to ground truth
4. **Calculate Metrics** → Precision, Recall, F1 per snippet
5. **Generate Leaderboard** → Rank by average F1 score

### Scoring Example

```
Snippet: cache_management
Expected: [CACHE_BLOCK_SIZE, CACHE_CAPACITY, CACHE_ORGANIZATION]
Extracted: [CACHE_BLOCK_SIZE, CACHE_CAPACITY]

True Positives:  2
False Positives: 0
False Negatives: 1

Precision: 2/2 = 1.00
Recall:    2/3 = 0.67
F1:        2 × (1.00 × 0.67)/(1.00 + 0.67) = 0.80
```

## 🏆 Key Achievements

1. ✅ **Comprehensive Prompt** – Covers named, unnamed, config-dependent parameters
2. ✅ **18-Model Benchmark** – Tests free models from 2 major providers
3. ✅ **High Performance** – 8 models achieved F1 ≥ 0.800
4. ✅ **Reproducible Results** – Anyone with API keys can verify
5. ✅ **Production-Ready Code** – Error handling, logging, export formats

## 🛠️ Requirements

**Python**: 3.9+

**Dependencies** (all in requirements.txt):

- `httpx` – HTTP client
- `pyyaml` – YAML parsing
- `python-dotenv` – Environment variables

**API Keys** (free tiers available):

- GroqCloud: https://console.groq.com/keys
- OpenRouter: https://openrouter.ai/keys

## 📖 Usage Examples

```bash
# Test all models (takes ~5 minutes)
python Code/main.py

# Test only fast models
python Code/main.py --model llama-3.1-8b-instant

# Test with lower temperature
python Code/main.py --provider groq --temperature 0.1

# List available models
python Code/main.py --list
```

## 🎓 Challenge Requirements Met

| Requirement                   | Status | Evidence                                           |
| ----------------------------- | ------ | -------------------------------------------------- |
| Extraction prompt design      | ✅     | `docs/extraction_prompt.md`                        |
| Prompt engineering techniques | ✅     | CoT, Few-Shot, Self-Consistency in `docs/SKILL.md` |
| Hallucination prevention      | ✅     | Negative examples, grounding requirements          |
| YAML output format            | ✅     | Schema in `docs/README.md` + sample results        |
| Working implementation        | ✅     | `Code/` with 18 models tested                      |
| Quality metrics               | ✅     | Precision/Recall/F1 in benchmark results           |

## 📧 Submission

**Package:** Entire `Task-1/` directory
**Format:** ZIP or GitHub repository
**Size:** ~50KB (excluding results JSON, ~200KB with results)

See [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md) for detailed submission guide.

## 📄 License

Submitted for Linux Foundation RISC-V LFX Mentorship Coding Challenge.

## 🙏 Acknowledgments

- **RISC-V International** – For specification standards
- **GroqCloud** – For free high-speed inference
- **OpenRouter** – For unified LLM access
- **Linux Foundation** – For mentorship opportunity

---

**For questions or clarifications, refer to the comprehensive documentation in [`docs/README.md`](docs/README.md).**
