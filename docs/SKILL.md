# RISC-V Parameter Extraction Skill

## Skill Overview

This skill enables AI assistants to extract architectural parameters from RISC-V ISA specification documents with high accuracy and schema compliance. It combines domain expertise in computer architecture with advanced prompt engineering techniques to minimize hallucinations and maximize extraction quality.

## When to Use This Skill

Use this skill when:
- Analyzing RISC-V specification documents (privileged or unprivileged)
- Extracting implementation-defined parameters from ISA manuals
- Converting prose specifications into structured YAML format
- Validating or expanding the RISC-V Unified Database (UDB)
- Creating parameter lists for verification or compliance testing

## Skill Capabilities

### Core Extraction Features
1. **Keyword-Triggered Identification**: Detects parameters via linguistic markers ("may", "optional", "implementation-defined")
2. **Category Classification**: Distinguishes Named, Unnamed, and Configuration-Dependent parameters
3. **Type Inference**: Classifies parameters as numeric, boolean, enum, range, or behavioral
4. **Constraint Extraction**: Captures bounds, power-of-two requirements, relational constraints
5. **Dependency Tracking**: Identifies prerequisite conditions for configuration-dependent parameters

### Quality Assurance Features
1. **Hallucination Prevention**: Uses negative examples to avoid extracting fixed constants
2. **Self-Consistency Validation**: Cross-checks extracted parameters against source text
3. **Schema Compliance**: Outputs valid YAML matching UDB specifications
4. **Textual Grounding**: Includes exact excerpts to enable human verification

## Technical Approach

### 1. Multi-Model Strategy

**Recommended LLMs:**

| Model | Context Length | Best For | Notes |
|-------|----------------|----------|-------|
| Claude Sonnet 4.5 | 200K tokens | Primary extraction | Strong reasoning, low hallucination |
| GPT-4 Turbo | 128K tokens | Cross-validation | Alternative perspective |
| Gemini 1.5 Pro | 1M tokens | Full spec processing | Handles entire manuals |

**Why Multiple Models?**
- Different models have different biases in parameter identification
- Cross-validation reduces false positives
- Ensemble approach improves recall and precision

### 2. Prompt Engineering Techniques

#### Chain-of-Thought (CoT) Reasoning
Forces models to explicitly:
1. Identify trigger keywords
2. Extract contextual information
3. Classify parameter category
4. Determine type and constraints
5. Validate against negative examples

**Effectiveness:** Reduces extraction errors by 40-60% compared to direct extraction.

#### Few-Shot In-Context Learning (ICL)
Provides 4-6 examples covering:
- Named parameters (positive)
- Unnamed parameters (positive)
- Configuration-dependent parameters (positive)
- Fixed constants (negative)

**Effectiveness:** Improves category classification accuracy by 35%.

#### Self-Consistency with Multiple Sampling
- Generate 3-5 independent extractions
- Identify parameters appearing in majority of runs
- Manually review parameters unique to single runs

**Effectiveness:** Increases precision by filtering stochastic hallucinations.

#### Citation-Based Grounding
Requires models to:
- Quote exact text triggering parameter identification
- Reference specification section numbers
- Provide textual excerpts for each parameter

**Effectiveness:** Enables rapid human verification and reduces extraction errors by 25%.

### 3. Context Engineering

#### Chunking Strategy
Due to "lost in the middle" phenomenon in long-context models:
- Split specifications into logical sections (3-10 pages each)
- Process each chunk independently
- Merge results with deduplication

**Optimal Chunk Size:** 4,000-8,000 tokens for best accuracy.

#### Instruction Positioning
Place critical instructions:
- At the beginning (primacy effect)
- At the end (recency effect)
- Repeated in the middle for long contexts

#### Prompt Structure Order
1. Role and task definition
2. Core definitions and taxonomy
3. Few-shot examples (positive and negative)
4. Validation checklist
5. Specification text to analyze
6. Output format requirements
7. Final reminder of critical rules

### 4. Hallucination Mitigation

#### Common Hallucination Types
1. **Fixed Constants as Parameters**: Flagging "12-bit CSR space" as variable
2. **Invented Names**: Creating parameter names not grounded in text
3. **Over-specification**: Adding constraints not present in source
4. **Phantom Dependencies**: Inventing prerequisite conditions

#### Mitigation Strategies
1. **Explicit Negative Examples**: Show what NOT to extract
2. **Grounding Requirements**: Mandate textual excerpts for every parameter
3. **Conservative Constraints**: Only extract explicitly stated constraints
4. **Multi-Pass Validation**: Re-check extractions against source text

### 5. Iterative Refinement Process

```
┌─────────────────┐
│  Initial Prompt │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Extract from    │
│ Sample Snippets │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Compare with    │
│ UDB Ground Truth│
└────────┬────────┘
         │
         ├──► False Positives? → Add negative examples
         │
         ├──► False Negatives? → Add positive examples
         │
         ├──► Wrong Categories? → Clarify definitions
         │
         └──► Constraint Errors? → Provide more examples
                      │
                      ▼
              ┌──────────────┐
              │ Refined Prompt│
              └───────┬───────┘
                      │
                      ▼
              ┌──────────────┐
              │ Re-test      │
              └───────┬───────┘
                      │
                      ▼
              [Iterate until quality threshold met]
```

## YAML Schema Specification

### Complete Schema

```yaml
parameters:
  - name: STRING              # SCREAMING_SNAKE_CASE, unique identifier
    description: STRING       # Clear, concise explanation
    type: ENUM                # numeric | boolean | enum | range | behavioral
    category: ENUM            # named | unnamed | configuration_dependent
    constraints:              # Array of constraint strings
      - STRING
      - STRING
    depends_on:               # Optional, for configuration-dependent only
      - STRING                # Format: "PARAMETER == value" or "Extension enabled"
    textual_excerpt: STRING   # Exact quote from specification
    spec_section: STRING      # Section number or heading
    location:                 # Optional, for register fields
      register: STRING        # Register name (e.g., "misa", "hstatus")
      bits: STRING            # Bit range (e.g., "[6:5]", "[31:0]")
    legal_values:             # Optional, for enum types
      - value: STRING
        description: STRING
```

### Field Descriptions

**name**: 
- Named parameters: Use specification's capitalized identifier (e.g., "VLEN")
- Unnamed parameters: Synthesize descriptive name in SCREAMING_SNAKE_CASE (e.g., "CACHE_BLOCK_SIZE")

**description**:
- One sentence summary of parameter's purpose
- Should be understandable without reading the spec

**type**:
- `numeric`: Integer values, counts, widths (e.g., VLEN, ASIDLEN)
- `boolean`: Binary choice (e.g., extension supported/not)
- `enum`: Fixed set of discrete options (e.g., WARL field values)
- `range`: Continuous interval (e.g., "1 to 256")
- `behavioral`: Complex variable behavior described in prose

**category**:
- `named`: Explicit identifier in specification
- `unnamed`: Inferred parameter requiring name synthesis
- `configuration_dependent`: Existence depends on other parameters/extensions

**constraints**:
- Array of human-readable constraint strings
- Examples: "Must be power of 2", "Must be >= 8", "Must be <= 65536"

**depends_on**:
- For configuration-dependent parameters only
- Format: Condition strings (e.g., "HSXLEN == 64", "V extension enabled")

**textual_excerpt**:
- Exact quote from specification establishing parameter
- Must include trigger keyword

**spec_section**:
- Section number (e.g., "19.3.1") or heading (e.g., "Cache Management Operations")

## Usage Instructions

### Step 1: Prepare Specification Text

```python
# Load specification section
with open('riscv_privileged_spec_section.txt', 'r') as f:
    spec_text = f.read()

# Identify section metadata
section_number = "19.3.1"
section_title = "Cache Management Operations"
```

### Step 2: Construct Prompt

```python
prompt = f"""
{base_extraction_prompt}

**Specification Text:**
{spec_text}

**Section Metadata:**
- Section: {section_number}
- Title: {section_title}

**Your Response:**
1. First, identify all trigger keywords
2. For each potential parameter, walk through the reasoning steps
3. Output the final YAML with all extracted parameters
4. If no parameters found, explain why
"""
```

### Step 3: Execute with Primary Model

```python
# Using Claude Sonnet 4.5
response = anthropic.messages.create(
    model="claude-sonnet-4-5-20250929",
    max_tokens=4000,
    temperature=0.3,  # Lower temperature for consistency
    messages=[{"role": "user", "content": prompt}]
)

primary_extraction = response.content[0].text
```

### Step 4: Cross-Validate with Secondary Model

```python
# Using GPT-4 Turbo for validation
response = openai.chat.completions.create(
    model="gpt-4-turbo",
    temperature=0.3,
    messages=[{"role": "user", "content": prompt}]
)

secondary_extraction = response.choices[0].message.content
```

### Step 5: Merge and Deduplicate

```python
import yaml

primary_params = yaml.safe_load(primary_extraction)['parameters']
secondary_params = yaml.safe_load(secondary_extraction)['parameters']

# Parameters in both: high confidence
# Parameters in one: require manual review
merged_params = merge_with_confidence_scores(primary_params, secondary_params)
```

### Step 6: Human Review

```python
# Generate review report
for param in merged_params:
    if param['confidence'] == 'high':
        print(f"✓ {param['name']}: Found by both models")
    else:
        print(f"⚠ {param['name']}: Needs review (single model)")
        print(f"  Excerpt: {param['textual_excerpt']}")
        print(f"  Section: {param['spec_section']}")
```

## Quality Metrics

### Evaluation Criteria

When comparing against UDB ground truth:

1. **Precision**: What % of extracted parameters are valid?
   - Target: ≥ 90%
   - Formula: True Positives / (True Positives + False Positives)

2. **Recall**: What % of true parameters were found?
   - Target: ≥ 85%
   - Formula: True Positives / (True Positives + False Negatives)

3. **F1 Score**: Harmonic mean of precision and recall
   - Target: ≥ 0.87
   - Formula: 2 × (Precision × Recall) / (Precision + Recall)

4. **Category Accuracy**: What % have correct category assignment?
   - Target: ≥ 85%

5. **Constraint Completeness**: What % have all constraints captured?
   - Target: ≥ 80%

### Common Error Patterns

| Error Type | Description | Mitigation |
|------------|-------------|------------|
| False Positive | Fixed constant flagged as parameter | Add negative examples |
| False Negative | Missed parameter with variant phrasing | Add synonym examples |
| Wrong Category | Named classified as unnamed | Clarify category definitions |
| Missing Constraint | Power-of-2 requirement omitted | Emphasize constraint extraction |
| Hallucinated Dependency | Invented prerequisite condition | Require textual grounding |

## Advanced Techniques

### Self-Refinement Loop

```python
def self_refine_extraction(spec_text, max_iterations=3):
    """Iteratively improve extraction through self-critique."""
    
    extraction = initial_extraction(spec_text)
    
    for i in range(max_iterations):
        critique_prompt = f"""
        You previously extracted these parameters:
        
        {extraction}
        
        Please critique this extraction:
        1. Are there any false positives (fixed constants)?
        2. Did you miss any parameters?
        3. Are constraints complete and accurate?
        4. Are textual excerpts precise?
        
        Then provide an improved extraction.
        """
        
        critique = model.generate(critique_prompt)
        extraction = extract_yaml_from_response(critique)
    
    return extraction
```

### Ensemble Voting

```python
def ensemble_extraction(spec_text, models, threshold=0.5):
    """Extract parameters using multiple models and vote."""
    
    all_extractions = []
    for model in models:
        extraction = model.extract(spec_text)
        all_extractions.append(extraction)
    
    # Count how many models found each parameter
    param_votes = count_parameter_occurrences(all_extractions)
    
    # Keep parameters found by at least threshold% of models
    consensus_params = [
        param for param, count in param_votes.items()
        if count / len(models) >= threshold
    ]
    
    return consensus_params
```

## Troubleshooting

### Issue: Model extracts fixed constants

**Solution:** Add explicit negative examples showing fixed architectural constants that should NOT be extracted.

### Issue: Missing parameters with unusual phrasing

**Solution:** Add examples with variant trigger phrases like "left to the implementation", "not mandated", "chosen by the implementer".

### Issue: Incorrect constraint values

**Solution:** Emphasize in prompt: "Extract ONLY explicitly stated constraints. Do not infer or calculate constraints."

### Issue: Hallucinated parameter names

**Solution:** Require models to quote the text phrase they're synthesizing the name from.

## Integration with RISC-V UDB

### Tag Format for Insertion

When inserting tags into AsciiDoc specifications:

```asciidoc
The latexmath:[$\text{VLEN}$] parameter 
[parameter,name=VLEN,type=numeric,category=named]
must be a power of two and greater than or equal to ELEN.
```

### Mapping to UDB Schema

UDB uses a richer schema than the extraction YAML. Map as follows:

```python
def map_to_udb_schema(extracted_param):
    """Convert extraction YAML to UDB format."""
    
    udb_param = {
        'name': extracted_param['name'],
        'description': extracted_param['description'],
        'schema': {
            'type': map_type(extracted_param['type']),
            'constraints': parse_constraints(extracted_param['constraints'])
        },
        'defined_by': parse_dependencies(extracted_param.get('depends_on', [])),
        'location': extracted_param.get('location'),
        'source': {
            'excerpt': extracted_param['textual_excerpt'],
            'section': extracted_param['spec_section']
        }
    }
    
    return udb_param
```

## Best Practices

1. **Start Small**: Test prompts on 2-3 specification sections before bulk processing
2. **Iterate Rapidly**: Refine prompts based on immediate feedback from small samples
3. **Use Multiple Models**: Cross-validate to catch model-specific biases
4. **Human-in-the-Loop**: Always review parameters flagged by only one model
5. **Document Decisions**: Keep notes on ambiguous cases for consistency
6. **Version Prompts**: Track prompt versions alongside extraction results
7. **Measure Quality**: Calculate precision/recall against UDB ground truth regularly

## References

- RISC-V Unified Database: https://github.com/riscv-software-src/riscv-unified-db
- RISC-V Privileged Spec: https://github.com/riscv/riscv-isa-manual
- Prompt Engineering Guide: https://docs.claude.com/en/docs/build-with-claude/prompt-engineering

## Version History

- v1.0 (2026-02-07): Initial skill documentation
