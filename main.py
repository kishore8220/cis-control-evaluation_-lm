from langchain_ollama import OllamaLLM
from langchain_groq import ChatGroq
import os
llm = OllamaLLM(
    model="llama3",
    base_url="http://172.20.10.2:11434",
    temperature=0
)


def load_file(file_path):
    """
    Load content from a file (.conf, .cfg, .txt, etc.)
    
    Args:
        file_path: Path to the file
        
    Returns:
        File content as string or empty string if file doesn't exist
    """
    try:
        if not os.path.exists(file_path):
            print(f"Warning: File '{file_path}' not found!")
            return ""
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        print(f"✓ Loaded: {file_path} ({len(content)} bytes)")
        return content
    
    except Exception as e:
        print(f"Error reading file '{file_path}': {e}")
        return ""

def build_prompt(control, config):
    return f"""You are a security configuration compliance auditor. Your task is to verify if a configuration meets CIS control requirements.

ANALYSIS STEPS:

Step 1: READ THE CIS_CONTROL "Audit" SECTION
- Extract ALL requirements listed under "Audit:"
- Every line that says "set <parameter>" is a MANDATORY requirement
- Count how many requirements are specified

Step 2: EXAMINE THE CONFIG_FILE
- Find the configuration section mentioned in CIS_CONTROL
- Check if EVERY required parameter from Step 1 exists
- Verify each parameter has a valid value

Step 3: DETERMINE STATUS

SKIPPED:
- The configuration section does NOT exist in CONFIG_FILE at all
- Example: CIS requires "config system dns" but CONFIG_FILE has no such block

FAIL:
- The configuration section exists BUT one or more MANDATORY parameters are MISSING
- OR a parameter exists but has no value or invalid value
- If Audit says "MUST include: set primary" and "set secondary" → BOTH are mandatory
- Missing even ONE mandatory parameter = FAIL

PASS:
- The configuration section exists
- AND every single mandatory parameter listed in Audit section is present
- AND each has a valid value

CRITICAL RULES:
- In the Audit section, if multiple "set <param>" lines are listed, ALL are mandatory
- Do NOT interpret any requirement as optional unless explicitly stated
- "MUST include" means ALL items listed are required
- Evidence must quote actual lines from CONFIG_FILE
- If a required parameter is missing, explicitly state which one

REQUIRED OUTPUT FORMAT (JSON only):
{{
  "control_id": "<extract from CIS_CONTROL title>",
  "status": "PASS" | "FAIL" | "SKIPPED",
  "evidence": "<exact lines from CONFIG_FILE showing what's present/missing>",
  "remediation": "<exact text from CIS_CONTROL Remediation section>"
}}

---

CIS_CONTROL:
{control}

---

CONFIG_FILE:
{config}

---

VERIFY: Count the requirements in Audit section, then verify each one exists in CONFIG_FILE.
Output JSON only:"""

def audit_config(cis_control_file, config_file):
    """
    Main function to audit a configuration file against a CIS control
    
    Args:
        cis_control_file: Path to CIS control file (.txt, .conf, etc.)
        config_file: Path to configuration file (.cfg, .conf, etc.)
    """
    print("\n" + "="*60)
    print("Configuration Compliance Audit")
    print("="*60 + "\n")
    
    # Load files
    cis_control = load_file(cis_control_file)
    device_config = load_file(config_file)
    
    # Check if files loaded successfully
    if not cis_control:
        print("\n❌ Error: CIS control file is empty or couldn't be loaded")
        return
    
    if not device_config:
        print("\n⚠️  Warning: Configuration file is empty or couldn't be loaded")
        print("Proceeding with empty config (will return SKIPPED)\n")
    
    # Build prompt and invoke LLM
    print("\n🔍 Analyzing configuration...\n")
    prompt = build_prompt(cis_control, device_config)
    result = llm.invoke(prompt)
    
    print("="*60)
    print("AUDIT RESULT")
    print("="*60)
    print(result)
    print("="*60 + "\n")
    
    return result

# Example usage
if __name__ == "__main__":
    cis_control_file = "cis_control_1.1.txt"
    config_file = "device_config.cfg"
    
    audit_config(cis_control_file, config_file)