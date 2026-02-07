"""
Extraction prompt and test snippets for RISC-V architectural parameter extraction.

Contains:
- SYSTEM_PROMPT: The system-level instruction for the extraction task.
- TEST_SNIPPETS: A list of specification snippets used to benchmark models.
- GROUND_TRUTH: Expected parameters per snippet for automated scoring.
"""

# ---------------------------------------------------------------------------
# System prompt (derived from docs/extraction_prompt.md)
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are an expert AI assistant specializing in extracting architectural parameters \
from RISC-V ISA specifications.

An **architectural parameter** is a feature, value, behavior, or constraint that:
1. Is architecturally visible to software
2. Is allowed to vary between compliant implementations
3. Is explicitly marked as implementation-defined or optional

## Trigger Keywords
Parameters are indicated by: "may", "might", "should", "could", "optional", \
"optionally", "implementation-defined", "implementation-specific", \
"implementation-dependent", "configurable", "variable".

## What Are NOT Parameters
Exclude:
- Fixed architectural constants (e.g., "12-bit CSR address space")
- Standard instruction encodings
- Normative requirements ("must be", "shall be" without optionality)
- Reserved fields (unless writing behavior is implementation-defined)

## Extraction Process (Chain-of-Thought)
For each snippet:
1. Identify trigger keywords
2. Extract context (subject, property that varies, constraints)
3. Classify: named / unnamed / configuration_dependent
4. Determine type: numeric / boolean / enum / range / behavioral
5. Extract constraints
6. Capture textual evidence (exact quote)

## Output Format
Return ONLY valid YAML matching this schema:

```yaml
parameters:
  - name: PARAMETER_NAME
    description: "What this parameter controls"
    type: numeric|boolean|enum|range|behavioral
    category: named|unnamed|configuration_dependent
    constraints:
      - "Constraint description"
    depends_on:          # omit if none
      - "CONDITION"
    textual_excerpt: "Exact quote from specification"
    spec_section: "Section heading or number"
```

## Few-Shot Examples

### Example 1 – Named Parameter
Input: "VLEN must be a power of two and must be ≥ ELEN. Upper bound 2^16."
Output:
```yaml
parameters:
  - name: VLEN
    description: "Number of bits in a single vector register"
    type: numeric
    category: named
    constraints:
      - "Must be a power of 2"
      - "Must be >= ELEN"
      - "Must be <= 65536"
    depends_on:
      - "V extension enabled"
    textual_excerpt: "VLEN must be a power of two and must be greater than or equal to ELEN"
    spec_section: "Vector Extension"
```

### Example 2 – Unnamed Parameter
Input: "The capacity and organization of a cache and the size of a cache block \
are both implementation-specific."
Output:
```yaml
parameters:
  - name: CACHE_BLOCK_SIZE
    description: "Size in bytes of a cache block"
    type: numeric
    category: unnamed
    constraints:
      - "Must be naturally aligned power of 2"
    textual_excerpt: "the size of a cache block are both implementation-specific"
    spec_section: "Cache Management Operations"
```

### Example 3 – Negative (NOT a parameter)
Input: "The standard RISC-V ISA sets aside a 12-bit encoding space for up to 4,096 CSRs."
Output:
```yaml
parameters: []
# The 12-bit CSR address space is a fixed architectural constant.
```

## Validation Checklist
Before outputting each parameter, confirm:
- Contains a trigger keyword from the text
- Is architecturally visible to software
- Varies between implementations
- Has textual evidence
- Constraints match specification
- Name follows SCREAMING_SNAKE_CASE (for unnamed)
- Type is correct
- Dependencies captured (if any)

## Self-Consistency Check
After extraction, review for hallucinations, over-extraction, under-extraction, \
and constraint accuracy.

Now extract all architectural parameters from the specification text provided \
by the user. Output ONLY the YAML.\
"""

# ---------------------------------------------------------------------------
# Test snippets (from real RISC-V specification text)
# ---------------------------------------------------------------------------

TEST_SNIPPETS = [
    {
        "id": "cache_management",
        "title": "Cache Management Operations (Privileged Spec 19.3.1)",
        "text": (
            "The capacity and organization of a cache and the size of a cache "
            "block are both implementation-specific, and the execution "
            "environment provides software a means to discover information "
            "about the caches and cache blocks in a system. In the initial "
            "set of CMO extensions, the size of a cache block shall be "
            "uniform throughout the system."
        ),
        "expected_params": ["CACHE_BLOCK_SIZE", "CACHE_CAPACITY", "CACHE_ORGANIZATION"],
    },
    {
        "id": "vector_extension",
        "title": "Vector Extension Parameters",
        "text": (
            "VLEN (Vector Register Length) is defined as the number of bits "
            "in a single vector register. VLEN must be a power of two and "
            "must be greater than or equal to ELEN. The specification sets "
            "an upper bound of 2^16 bits. "
            "ELEN is the maximum size in bits of a vector element that any "
            "operation can produce or consume. ELEN must be a power of two "
            "and greater than or equal to 8."
        ),
        "expected_params": ["VLEN", "ELEN"],
    },
    {
        "id": "hypervisor_vsxl",
        "title": "Hypervisor Extension – VSXL field",
        "text": (
            "When HSXLEN=32, the VSXL field does not exist. When HSXLEN=64, "
            "VSXL is encoded in bits [6:5] and acts as a WARL field "
            "controlling the effective XLEN for VS-mode."
        ),
        "expected_params": ["HSTATUS_VSXL"],
    },
    {
        "id": "csr_negative",
        "title": "CSR Address Space (Negative – no parameters expected)",
        "text": (
            "The standard RISC-V ISA sets aside a 12-bit encoding space "
            "(csr[11:0]) for up to 4,096 CSRs. The top two bits "
            "(csr[11:10]) indicate whether the register is read/write "
            "(00, 01, or 10) or read-only (11)."
        ),
        "expected_params": [],
    },
    {
        "id": "mcause_reset",
        "title": "Machine-Level ISA – mcause reset value",
        "text": (
            "The reset value of the mcause register is implementation-defined. "
            "While the value is implementation-specific, it should indicate "
            "the cause of the reset (e.g., power-on reset, watchdog timeout)."
        ),
        "expected_params": ["MCAUSE_RESET_VALUE"],
    },
    {
        "id": "asid",
        "title": "Supervisor Extension – ASID",
        "text": (
            "The satp register contains the ASID field of width ASIDLEN, "
            "which is implementation-defined and may be zero if ASIDs are "
            "not supported. The implementation may support any ASIDLEN value "
            "between 0 and 16 inclusive."
        ),
        "expected_params": ["ASIDLEN"],
    },
]


# ---------------------------------------------------------------------------
# Helper: Build the user message for a given snippet
# ---------------------------------------------------------------------------

def build_user_prompt(snippet: dict) -> str:
    """Return the user message for a test snippet."""
    return (
        f"## Specification Text\n\n"
        f"**Section**: {snippet['title']}\n\n"
        f"{snippet['text']}\n\n"
        f"Extract all architectural parameters from the above text. "
        f"Output ONLY valid YAML."
    )
