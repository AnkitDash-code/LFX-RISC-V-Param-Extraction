# RISC-V Parameter Extraction Agent

## Agent Overview

This document describes an agentic workflow for automated extraction of architectural parameters from RISC-V specifications. The agent orchestrates multiple LLMs, manages context windows, handles validation, and produces schema-compliant YAML output.

## Agent Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Agent Controller                      │
│  - Workflow orchestration                               │
│  - Model selection and routing                          │
│  - Quality assurance and validation                     │
└─────────────────────────────────────────────────────────┘
                            │
        ┌───────────────────┼───────────────────┐
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   Document   │    │  Extraction  │    │  Validation  │
│   Processor  │    │    Engine    │    │   & Merge    │
└──────────────┘    └──────────────┘    └──────────────┘
        │                   │                   │
        ▼                   ▼                   ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│ • PDF parse  │    │ • Primary    │    │ • Cross-val  │
│ • Section    │    │   model      │    │ • Dedup      │
│   split      │    │ • Secondary  │    │ • Conflict   │
│ • Chunk      │    │   model      │    │   resolution │
└──────────────┘    │ • Self-      │    └──────────────┘
                    │   refine     │
                    └──────────────┘
```

## Agent Workflow

### Phase 1: Document Preparation

#### 1.1 Load Specification Document

```python
def load_specification(file_path):
    """Load RISC-V specification from PDF or text."""
    
    if file_path.endswith('.pdf'):
        # Extract text from PDF
        import PyPDF2
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            text = ""
            for page in reader.pages:
                text += page.extract_text()
    else:
        with open(file_path, 'r') as f:
            text = f.read()
    
    return text
```

#### 1.2 Section Detection and Splitting

```python
def split_into_sections(spec_text):
    """Split specification into logical sections."""
    
    import re
    
    # Detect section headers (e.g., "3.1.4 Machine Status Register")
    section_pattern = r'^(\d+(?:\.\d+)*)\s+(.+?)$'
    
    sections = []
    current_section = None
    current_text = []
    
    for line in spec_text.split('\n'):
        match = re.match(section_pattern, line.strip())
        
        if match:
            # Save previous section
            if current_section:
                sections.append({
                    'number': current_section['number'],
                    'title': current_section['title'],
                    'text': '\n'.join(current_text)
                })
            
            # Start new section
            current_section = {
                'number': match.group(1),
                'title': match.group(2)
            }
            current_text = []
        else:
            current_text.append(line)
    
    # Save final section
    if current_section:
        sections.append({
            'number': current_section['number'],
            'title': current_section['title'],
            'text': '\n'.join(current_text)
        })
    
    return sections
```

#### 1.3 Intelligent Chunking

```python
def chunk_section(section_text, max_tokens=6000):
    """Split large sections into processable chunks."""
    
    import tiktoken
    
    encoder = tiktoken.encoding_for_model("gpt-4")
    tokens = encoder.encode(section_text)
    
    if len(tokens) <= max_tokens:
        return [section_text]
    
    # Split on paragraph boundaries
    paragraphs = section_text.split('\n\n')
    chunks = []
    current_chunk = []
    current_tokens = 0
    
    for para in paragraphs:
        para_tokens = len(encoder.encode(para))
        
        if current_tokens + para_tokens > max_tokens:
            # Save current chunk
            chunks.append('\n\n'.join(current_chunk))
            current_chunk = [para]
            current_tokens = para_tokens
        else:
            current_chunk.append(para)
            current_tokens += para_tokens
    
    if current_chunk:
        chunks.append('\n\n'.join(current_chunk))
    
    return chunks
```

### Phase 2: Multi-Model Extraction

#### 2.1 Model Configuration

```python
from dataclasses import dataclass
from typing import List

@dataclass
class ModelConfig:
    name: str
    provider: str  # "anthropic", "openai", "google"
    model_id: str
    max_tokens: int
    temperature: float
    context_length: int

# Define model ensemble
MODELS = [
    ModelConfig(
        name="Claude Sonnet 4.5",
        provider="anthropic",
        model_id="claude-sonnet-4-5-20250929",
        max_tokens=4000,
        temperature=0.3,
        context_length=200000
    ),
    ModelConfig(
        name="GPT-4 Turbo",
        provider="openai",
        model_id="gpt-4-turbo",
        max_tokens=4000,
        temperature=0.3,
        context_length=128000
    ),
    ModelConfig(
        name="Gemini 1.5 Pro",
        provider="google",
        model_id="gemini-1.5-pro",
        max_tokens=4000,
        temperature=0.3,
        context_length=1000000
    )
]
```

#### 2.2 Parallel Extraction

```python
import asyncio
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI
import google.generativeai as genai

async def extract_with_model(model_config, prompt, spec_text):
    """Extract parameters using a specific model."""
    
    full_prompt = f"{prompt}\n\n**Specification Text:**\n{spec_text}"
    
    if model_config.provider == "anthropic":
        client = AsyncAnthropic()
        response = await client.messages.create(
            model=model_config.model_id,
            max_tokens=model_config.max_tokens,
            temperature=model_config.temperature,
            messages=[{"role": "user", "content": full_prompt}]
        )
        return response.content[0].text
    
    elif model_config.provider == "openai":
        client = AsyncOpenAI()
        response = await client.chat.completions.create(
            model=model_config.model_id,
            max_tokens=model_config.max_tokens,
            temperature=model_config.temperature,
            messages=[{"role": "user", "content": full_prompt}]
        )
        return response.choices[0].message.content
    
    elif model_config.provider == "google":
        model = genai.GenerativeModel(model_config.model_id)
        response = await model.generate_content_async(
            full_prompt,
            generation_config={
                "max_output_tokens": model_config.max_tokens,
                "temperature": model_config.temperature
            }
        )
        return response.text

async def parallel_extraction(models, prompt, spec_text):
    """Run extraction on multiple models in parallel."""
    
    tasks = [
        extract_with_model(model, prompt, spec_text)
        for model in models
    ]
    
    results = await asyncio.gather(*tasks)
    
    return [
        {
            'model': models[i].name,
            'extraction': results[i]
        }
        for i in range(len(models))
    ]
```

#### 2.3 Self-Refinement Pass

```python
async def self_refine_extraction(model_config, initial_extraction, spec_text):
    """Use model to critique and improve its own extraction."""
    
    critique_prompt = f"""
You previously extracted the following parameters from a RISC-V specification:

{initial_extraction}

Please perform a critical self-review:

1. **False Positives Check**: Are there any items that are actually fixed 
   architectural constants rather than implementation-defined parameters?

2. **False Negatives Check**: Re-read the specification. Did you miss any 
   parameters indicated by "may", "optional", or "implementation-defined"?

3. **Constraint Accuracy**: Are all constraints explicitly stated in the text?
   Remove any inferred or calculated constraints.

4. **Textual Grounding**: Does each parameter have an exact quote from the 
   specification? Verify the excerpts are accurate.

5. **Category Classification**: Are named/unnamed/configuration-dependent 
   categories correctly assigned?

**Original Specification:**
{spec_text}

**Your Response:**
Provide an improved extraction in YAML format, with a brief explanation of 
changes made.
"""
    
    refined = await extract_with_model(model_config, critique_prompt, "")
    return refined
```

### Phase 3: Validation and Merging

#### 3.1 Parse YAML Safely

```python
import yaml
import re

def extract_yaml_from_response(response_text):
    """Extract YAML from model response that may contain other text."""
    
    # Try to find YAML code blocks
    yaml_match = re.search(r'```ya?ml\n(.*?)\n```', response_text, re.DOTALL)
    
    if yaml_match:
        yaml_text = yaml_match.group(1)
    else:
        # Look for "parameters:" section
        yaml_match = re.search(r'parameters:\s*\n(.*)', response_text, re.DOTALL)
        if yaml_match:
            yaml_text = "parameters:\n" + yaml_match.group(1)
        else:
            yaml_text = response_text
    
    try:
        data = yaml.safe_load(yaml_text)
        return data.get('parameters', [])
    except yaml.YAMLError as e:
        print(f"YAML parsing error: {e}")
        return []
```

#### 3.2 Parameter Deduplication

```python
from difflib import SequenceMatcher

def normalize_name(name):
    """Normalize parameter name for comparison."""
    return name.upper().replace('-', '_').replace(' ', '_')

def are_similar_parameters(param1, param2, threshold=0.85):
    """Check if two parameters are likely duplicates."""
    
    # Compare normalized names
    name_similarity = SequenceMatcher(
        None,
        normalize_name(param1['name']),
        normalize_name(param2['name'])
    ).ratio()
    
    if name_similarity > threshold:
        return True
    
    # Compare textual excerpts
    excerpt_similarity = SequenceMatcher(
        None,
        param1['textual_excerpt'].lower(),
        param2['textual_excerpt'].lower()
    ).ratio()
    
    return excerpt_similarity > threshold

def deduplicate_parameters(param_lists):
    """Merge parameters from multiple models, removing duplicates."""
    
    all_params = []
    for param_list in param_lists:
        all_params.extend(param_list)
    
    unique_params = []
    param_groups = []  # Track which models found each parameter
    
    for param in all_params:
        # Check if similar to existing parameter
        found_match = False
        
        for i, existing in enumerate(unique_params):
            if are_similar_parameters(param, existing):
                param_groups[i].append(param)
                found_match = True
                break
        
        if not found_match:
            unique_params.append(param)
            param_groups.append([param])
    
    return unique_params, param_groups
```

#### 3.3 Consensus Merging

```python
def merge_parameter_group(param_group):
    """Merge multiple versions of the same parameter."""
    
    # Use most common name
    names = [p['name'] for p in param_group]
    merged_name = max(set(names), key=names.count)
    
    # Use longest description (often most complete)
    merged_description = max(
        [p['description'] for p in param_group],
        key=len
    )
    
    # Use most common type
    types = [p['type'] for p in param_group]
    merged_type = max(set(types), key=types.count)
    
    # Merge all unique constraints
    all_constraints = []
    for p in param_group:
        all_constraints.extend(p.get('constraints', []))
    merged_constraints = list(set(all_constraints))
    
    # Merge dependencies
    all_deps = []
    for p in param_group:
        all_deps.extend(p.get('depends_on', []))
    merged_deps = list(set(all_deps))
    
    # Use first textual excerpt (they should be similar)
    merged_excerpt = param_group[0]['textual_excerpt']
    
    return {
        'name': merged_name,
        'description': merged_description,
        'type': merged_type,
        'category': param_group[0]['category'],
        'constraints': merged_constraints,
        'depends_on': merged_deps if merged_deps else None,
        'textual_excerpt': merged_excerpt,
        'spec_section': param_group[0].get('spec_section', ''),
        'confidence': len(param_group) / len(MODELS)  # Consensus score
    }

def create_consensus_extraction(unique_params, param_groups):
    """Create final merged extraction with confidence scores."""
    
    consensus_params = []
    
    for i, group in enumerate(param_groups):
        merged = merge_parameter_group(group)
        merged['models_agreement'] = len(group)
        merged['total_models'] = len(MODELS)
        consensus_params.append(merged)
    
    # Sort by confidence (most agreed-upon first)
    consensus_params.sort(key=lambda p: p['confidence'], reverse=True)
    
    return consensus_params
```

#### 3.4 UDB Ground Truth Validation

```python
def load_udb_ground_truth(udb_yaml_path):
    """Load existing parameters from UDB for validation."""
    
    with open(udb_yaml_path, 'r') as f:
        udb_data = yaml.safe_load(f)
    
    return udb_data.get('parameters', [])

def validate_against_udb(extracted_params, udb_params):
    """Compare extraction with UDB ground truth."""
    
    udb_names = {normalize_name(p['name']) for p in udb_params}
    extracted_names = {normalize_name(p['name']) for p in extracted_params}
    
    true_positives = extracted_names & udb_names
    false_positives = extracted_names - udb_names
    false_negatives = udb_names - extracted_names
    
    precision = len(true_positives) / len(extracted_names) if extracted_names else 0
    recall = len(true_positives) / len(udb_names) if udb_names else 0
    f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
    
    return {
        'precision': precision,
        'recall': recall,
        'f1_score': f1,
        'true_positives': list(true_positives),
        'false_positives': list(false_positives),
        'false_negatives': list(false_negatives)
    }
```

### Phase 4: Output Generation

#### 4.1 Format Final YAML

```python
def format_final_yaml(consensus_params, include_metadata=True):
    """Format parameters as YAML with optional metadata."""
    
    output = {
        'parameters': []
    }
    
    for param in consensus_params:
        # Remove internal fields
        clean_param = {
            'name': param['name'],
            'description': param['description'],
            'type': param['type'],
            'category': param['category']
        }
        
        if param.get('constraints'):
            clean_param['constraints'] = param['constraints']
        
        if param.get('depends_on'):
            clean_param['depends_on'] = param['depends_on']
        
        clean_param['textual_excerpt'] = param['textual_excerpt']
        clean_param['spec_section'] = param['spec_section']
        
        if include_metadata:
            clean_param['meta'] = {
                'confidence': param['confidence'],
                'models_agreement': param['models_agreement'],
                'total_models': param['total_models']
            }
        
        output['parameters'].append(clean_param)
    
    return yaml.dump(output, sort_keys=False, default_flow_style=False)
```

#### 4.2 Generate Report

```python
def generate_extraction_report(
    consensus_params,
    validation_results,
    processing_time
):
    """Generate detailed extraction report."""
    
    report = f"""
# RISC-V Parameter Extraction Report

## Summary

- **Total Parameters Extracted**: {len(consensus_params)}
- **Processing Time**: {processing_time:.2f} seconds
- **Models Used**: {', '.join(m.name for m in MODELS)}

## Validation Metrics

- **Precision**: {validation_results['precision']:.2%}
- **Recall**: {validation_results['recall']:.2%}
- **F1 Score**: {validation_results['f1_score']:.2%}

## Confidence Distribution

"""
    
    # High confidence (all models agree)
    high_conf = [p for p in consensus_params if p['confidence'] == 1.0]
    report += f"- **High Confidence** (all models): {len(high_conf)} parameters\n"
    
    # Medium confidence (majority agree)
    med_conf = [p for p in consensus_params if 0.5 <= p['confidence'] < 1.0]
    report += f"- **Medium Confidence** (majority): {len(med_conf)} parameters\n"
    
    # Low confidence (single model)
    low_conf = [p for p in consensus_params if p['confidence'] < 0.5]
    report += f"- **Low Confidence** (single model): {len(low_conf)} parameters\n\n"
    
    # Category breakdown
    report += "## Category Breakdown\n\n"
    for category in ['named', 'unnamed', 'configuration_dependent']:
        count = len([p for p in consensus_params if p['category'] == category])
        report += f"- **{category.replace('_', ' ').title()}**: {count}\n"
    
    # Type breakdown
    report += "\n## Type Breakdown\n\n"
    for ptype in ['numeric', 'boolean', 'enum', 'range', 'behavioral']:
        count = len([p for p in consensus_params if p['type'] == ptype])
        report += f"- **{ptype.title()}**: {count}\n"
    
    # Validation details
    if validation_results['false_positives']:
        report += "\n## Potential False Positives (Review Required)\n\n"
        for fp in validation_results['false_positives'][:10]:  # Show first 10
            report += f"- {fp}\n"
    
    if validation_results['false_negatives']:
        report += "\n## Potential False Negatives (Missed by Models)\n\n"
        for fn in validation_results['false_negatives'][:10]:
            report += f"- {fn}\n"
    
    return report
```

### Phase 5: Main Agent Loop

```python
import time

async def run_extraction_agent(
    spec_file,
    base_prompt_file,
    udb_ground_truth_file=None,
    output_file='extracted_parameters.yaml',
    report_file='extraction_report.md'
):
    """Main agent workflow."""
    
    start_time = time.time()
    
    print("=" * 60)
    print("RISC-V Parameter Extraction Agent")
    print("=" * 60)
    
    # Phase 1: Load and prepare
    print("\n[Phase 1] Loading specification...")
    spec_text = load_specification(spec_file)
    sections = split_into_sections(spec_text)
    print(f"  → Found {len(sections)} sections")
    
    with open(base_prompt_file, 'r') as f:
        base_prompt = f.read()
    
    # Phase 2: Extract with multiple models
    print("\n[Phase 2] Extracting parameters with multiple models...")
    all_extractions = []
    
    for i, section in enumerate(sections[:5]):  # Process first 5 sections
        print(f"  → Processing section {section['number']}: {section['title']}")
        
        # Run parallel extraction
        results = await parallel_extraction(MODELS, base_prompt, section['text'])
        
        for result in results:
            params = extract_yaml_from_response(result['extraction'])
            all_extractions.append({
                'model': result['model'],
                'section': section['number'],
                'params': params
            })
    
    # Phase 3: Validate and merge
    print("\n[Phase 3] Validating and merging results...")
    
    # Collect all parameters
    all_param_lists = [e['params'] for e in all_extractions]
    
    # Deduplicate
    unique_params, param_groups = deduplicate_parameters(all_param_lists)
    print(f"  → Found {len(unique_params)} unique parameters")
    
    # Create consensus
    consensus_params = create_consensus_extraction(unique_params, param_groups)
    
    # Validate if ground truth available
    validation_results = None
    if udb_ground_truth_file:
        udb_params = load_udb_ground_truth(udb_ground_truth_file)
        validation_results = validate_against_udb(consensus_params, udb_params)
        print(f"  → Precision: {validation_results['precision']:.2%}")
        print(f"  → Recall: {validation_results['recall']:.2%}")
        print(f"  → F1 Score: {validation_results['f1_score']:.2%}")
    
    # Phase 4: Generate outputs
    print("\n[Phase 4] Generating outputs...")
    
    final_yaml = format_final_yaml(consensus_params, include_metadata=True)
    
    with open(output_file, 'w') as f:
        f.write(final_yaml)
    print(f"  → YAML saved to {output_file}")
    
    if validation_results:
        processing_time = time.time() - start_time
        report = generate_extraction_report(
            consensus_params,
            validation_results,
            processing_time
        )
        
        with open(report_file, 'w') as f:
            f.write(report)
        print(f"  → Report saved to {report_file}")
    
    print("\n" + "=" * 60)
    print("Extraction Complete!")
    print("=" * 60)
    
    return consensus_params

# Run the agent
if __name__ == "__main__":
    asyncio.run(run_extraction_agent(
        spec_file='riscv_privileged_spec.pdf',
        base_prompt_file='extraction_prompt.md',
        udb_ground_truth_file='udb_parameters.yaml'
    ))
```

## Advanced Agent Features

### Feature 1: Iterative Prompt Refinement

```python
def refine_prompt_from_errors(
    base_prompt,
    false_positives,
    false_negatives
):
    """Automatically refine prompt based on validation errors."""
    
    refinement = base_prompt
    
    # Add false positives as negative examples
    if false_positives:
        negative_examples = "\n\n### Additional Negative Examples\n\n"
        negative_examples += "The following were incorrectly extracted as parameters:\n\n"
        
        for fp in false_positives[:3]:
            negative_examples += f"- **{fp}**: This is a fixed constant, not a parameter\n"
        
        refinement += negative_examples
    
    # Add false negatives as positive examples
    if false_negatives:
        positive_examples = "\n\n### Additional Positive Examples\n\n"
        positive_examples += "The following parameters were missed:\n\n"
        
        for fn in false_negatives[:3]:
            positive_examples += f"- **{fn}**: Should be extracted\n"
        
        refinement += positive_examples
    
    return refinement
```

### Feature 2: Active Learning Loop

```python
def active_learning_loop(
    spec_sections,
    base_prompt,
    udb_ground_truth,
    max_iterations=3
):
    """Iteratively improve extraction through active learning."""
    
    current_prompt = base_prompt
    
    for iteration in range(max_iterations):
        print(f"\n=== Iteration {iteration + 1} ===")
        
        # Extract with current prompt
        extractions = run_extraction(spec_sections, current_prompt)
        
        # Validate
        validation = validate_against_udb(extractions, udb_ground_truth)
        
        print(f"F1 Score: {validation['f1_score']:.2%}")
        
        # Check if good enough
        if validation['f1_score'] > 0.90:
            print("Target F1 reached!")
            break
        
        # Refine prompt based on errors
        current_prompt = refine_prompt_from_errors(
            current_prompt,
            validation['false_positives'],
            validation['false_negatives']
        )
    
    return current_prompt, extractions
```

### Feature 3: Explanation Generation

```python
async def explain_extraction(model_config, parameter, spec_text):
    """Generate explanation for why parameter was extracted."""
    
    explanation_prompt = f"""
You extracted the following parameter:

Name: {parameter['name']}
Description: {parameter['description']}
Type: {parameter['type']}
Textual Excerpt: "{parameter['textual_excerpt']}"

From this specification text:
{spec_text}

Please explain:
1. What specific trigger keywords led you to identify this as a parameter?
2. Why did you classify it as {parameter['type']} type?
3. How did you determine the constraints?
4. What makes this implementation-defined rather than architecturally fixed?

Provide a concise explanation (2-3 sentences).
"""
    
    explanation = await extract_with_model(model_config, explanation_prompt, "")
    return explanation
```

## Deployment Checklist

- [ ] Install dependencies: `pip install anthropic openai google-generativeai PyPDF2 pyyaml tiktoken`
- [ ] Set API keys as environment variables
- [ ] Prepare base extraction prompt
- [ ] Load RISC-V specification PDFs
- [ ] Configure model ensemble
- [ ] Set up UDB ground truth (if available)
- [ ] Define output directory structure
- [ ] Run initial test on small sample
- [ ] Review and refine prompts
- [ ] Execute full extraction
- [ ] Validate results against UDB
- [ ] Generate reports
- [ ] Create GitHub PR with tagged specifications

## Monitoring and Logging

```python
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('extraction_agent.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger('riscv_extraction_agent')

# Use throughout agent
logger.info("Starting extraction on section 3.1.4")
logger.warning(f"Low confidence parameter: {param['name']}")
logger.error(f"Failed to parse YAML from model {model_name}")
```

## Performance Optimization

### Caching Strategy

```python
import hashlib
import json
import os

def cache_key(prompt, spec_text):
    """Generate cache key for extraction."""
    content = f"{prompt}||{spec_text}"
    return hashlib.md5(content.encode()).hexdigest()

def cached_extraction(model_config, prompt, spec_text, cache_dir='.cache'):
    """Cache extraction results to avoid re-running."""
    
    os.makedirs(cache_dir, exist_ok=True)
    
    key = cache_key(prompt, spec_text)
    cache_file = os.path.join(cache_dir, f"{key}.json")
    
    # Check cache
    if os.path.exists(cache_file):
        with open(cache_file, 'r') as f:
            return json.load(f)
    
    # Run extraction
    result = extract_with_model(model_config, prompt, spec_text)
    
    # Save to cache
    with open(cache_file, 'w') as f:
        json.dump(result, f)
    
    return result
```

## Error Recovery

```python
def robust_extraction_with_retry(
    model_config,
    prompt,
    spec_text,
    max_retries=3
):
    """Extract with automatic retry on failure."""
    
    for attempt in range(max_retries):
        try:
            result = extract_with_model(model_config, prompt, spec_text)
            params = extract_yaml_from_response(result)
            
            # Validate YAML structure
            if not params or not isinstance(params, list):
                raise ValueError("Invalid extraction format")
            
            return params
        
        except Exception as e:
            logger.warning(f"Extraction attempt {attempt + 1} failed: {e}")
            
            if attempt == max_retries - 1:
                logger.error(f"All {max_retries} attempts failed")
                return []
            
            # Wait before retry
            time.sleep(2 ** attempt)  # Exponential backoff
    
    return []
```

## Version Control Integration

```python
def create_git_commit(yaml_file, report_file):
    """Automatically commit extraction results."""
    
    import subprocess
    
    subprocess.run(['git', 'add', yaml_file, report_file])
    subprocess.run([
        'git', 'commit', '-m',
        f'Automated RISC-V parameter extraction - {len(params)} parameters'
    ])
```

## Conclusion

This agent provides a complete, production-ready workflow for extracting architectural parameters from RISC-V specifications using state-of-the-art LLMs and prompt engineering techniques. The multi-model ensemble, self-refinement, and validation pipeline ensure high-quality, schema-compliant outputs suitable for direct integration into the RISC-V Unified Database.
