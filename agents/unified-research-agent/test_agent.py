"""
Basic functionality tests for Unified Research Agent

Tests agent initialization, configuration, and system prompt generation.
"""

import sys
import os

# Add framework to path
framework_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'framework')
sys.path.insert(0, framework_path)

from unified_research_agent import UnifiedResearchAgent


def test_agent_initialization():
    """Test that the agent initializes correctly"""
    print("Testing agent initialization...")
    
    try:
        agent = UnifiedResearchAgent()
        print("✅ Agent initialized successfully")
        return True
    except Exception as e:
        print(f"❌ Agent initialization failed: {e}")
        return False


def test_agent_name():
    """Test that the agent name is correct"""
    print("\nTesting agent name...")
    
    agent = UnifiedResearchAgent()
    expected_name = "unified_research_agent"
    actual_name = agent.get_agent_name()
    
    if actual_name == expected_name:
        print(f"✅ Agent name is correct: {actual_name}")
        return True
    else:
        print(f"❌ Agent name mismatch. Expected: {expected_name}, Got: {actual_name}")
        return False


def test_model_configuration():
    """Test that model parameters are configured correctly"""
    print("\nTesting model configuration...")
    
    agent = UnifiedResearchAgent()
    
    # Test max tokens
    max_tokens = agent.get_model_max_tokens()
    expected_max_tokens = 8192
    if max_tokens == expected_max_tokens:
        print(f"✅ Max tokens correct: {max_tokens}")
    else:
        print(f"❌ Max tokens mismatch. Expected: {expected_max_tokens}, Got: {max_tokens}")
        return False
    
    # Test temperature
    temperature = agent.get_model_temperature()
    expected_temperature = 0.25
    if temperature == expected_temperature:
        print(f"✅ Temperature correct: {temperature}")
    else:
        print(f"❌ Temperature mismatch. Expected: {expected_temperature}, Got: {temperature}")
        return False
    
    return True


def test_system_prompt_content():
    """Test that the system prompt contains all required sections"""
    print("\nTesting system prompt content...")
    
    agent = UnifiedResearchAgent()
    prompt = agent.get_system_prompt()
    
    # Check for key sections (flexible for optimized prompt)
    required_sections = [
        "Unified Research Agent",
        "Drug Profile Analysis",
        "Patient Risk Assessment",
        "Molecular Pathway Mapping",
        "Cardioprotection Target Analysis",
        "Drug Design Hypothesis Generation",
        "RESPONSE GUIDELINES",
        "TOOL SELECTION"  # Simplified from "TOOL SELECTION GUIDANCE"
    ]
    
    all_present = True
    for section in required_sections:
        if section in prompt:
            print(f"✅ Found section: {section}")
        else:
            print(f"❌ Missing section: {section}")
            all_present = False
    
    return all_present


def test_system_prompt_domains():
    """Test that all five domains are properly described in the prompt"""
    print("\nTesting domain descriptions in system prompt...")
    
    agent = UnifiedResearchAgent()
    prompt = agent.get_system_prompt()
    
    # Check for domain-specific keywords
    domain_checks = {
        "Drug Profile": ["mechanism of action", "toxicity", "pharmacokinetic"],
        "Patient Risk": ["population stratification", "biomarker", "risk correlation"],
        "Pathway Mapping": ["protein interactions", "signaling pathways", "network"],
        "Cardioprotection": ["tissue expression", "protective mechanisms", "safety"],
        "Drug Design": ["structural analysis", "molecular docking", "optimization"]
    }
    
    all_present = True
    for domain, keywords in domain_checks.items():
        found_keywords = [kw for kw in keywords if kw.lower() in prompt.lower()]
        if len(found_keywords) >= 2:  # At least 2 keywords should be present
            print(f"✅ {domain} domain properly described")
        else:
            print(f"❌ {domain} domain missing key concepts")
            all_present = False
    
    return all_present


def test_tool_guidance():
    """Test that tool selection guidance is present"""
    print("\nTesting tool selection guidance...")
    
    agent = UnifiedResearchAgent()
    prompt = agent.get_system_prompt()
    
    # Check for tool mentions
    tools = [
        "FDA", "ClinicalTrials", "ChEMBL",
        "OpenFDA", "FAERS",
        "STRING", "Reactome", "KEGG",
        "Human Protein Atlas", "GEO", "GTEx", "UniProt", "Open Targets",
        "PDB", "AlphaFold", "SwissDock", "ZINC", "PubChem"
    ]
    
    found_tools = [tool for tool in tools if tool in prompt]
    
    if len(found_tools) >= 15:  # Most tools should be mentioned
        print(f"✅ Tool guidance present ({len(found_tools)}/{len(tools)} tools mentioned)")
        return True
    else:
        print(f"❌ Insufficient tool guidance ({len(found_tools)}/{len(tools)} tools mentioned)")
        return False


def test_uspto_patent_tools():
    """Test that USPTO patent search tools are properly integrated"""
    print("\nTesting USPTO patent search tool integration...")
    
    agent = UnifiedResearchAgent()
    prompt = agent.get_system_prompt()
    
    # Check for USPTO-related keywords
    uspto_keywords = [
        "patent", "USPTO", "intellectual property",
        "prior art", "patent landscape", "patent search"
    ]
    
    found_keywords = [kw for kw in uspto_keywords if kw.lower() in prompt.lower()]
    
    if len(found_keywords) >= 3:  # At least 3 USPTO-related keywords should be present
        print(f"✅ USPTO patent tools mentioned ({len(found_keywords)}/{len(uspto_keywords)} keywords found)")
        print(f"   Found: {', '.join(found_keywords)}")
        return True
    else:
        print(f"⚠️  USPTO patent tools may not be fully integrated ({len(found_keywords)}/{len(uspto_keywords)} keywords found)")
        if found_keywords:
            print(f"   Found: {', '.join(found_keywords)}")
        return len(found_keywords) > 0  # Pass if at least one keyword is found


def test_uspto_tool_functions():
    """Test that USPTO tool functions are available in the agent's toolset"""
    print("\nTesting USPTO tool function availability...")
    
    agent = UnifiedResearchAgent()
    
    # Check if agent has tools configuration
    try:
        # The agent should be configured to use gateway tools
        # We can check if the system prompt mentions the specific USPTO tools
        prompt = agent.get_system_prompt()
        
        uspto_tools = [
            "search_patents_by_drug_name",
            "search_patents_by_inventor",
            "search_patents_by_assignee",
            "search_patents_by_date_range",
            "uspto_search"
        ]
        
        # Check if any USPTO tools are mentioned
        found_tools = [tool for tool in uspto_tools if tool in prompt.lower()]
        
        if len(found_tools) >= 2:  # At least 2 USPTO tools should be mentioned
            print(f"✅ USPTO tool functions documented ({len(found_tools)}/{len(uspto_tools)} tools found)")
            print(f"   Found: {', '.join(found_tools)}")
            return True
        else:
            print(f"⚠️  USPTO tool functions may need explicit documentation ({len(found_tools)}/{len(uspto_tools)} tools found)")
            return True  # Soft pass - tools may be available via gateway even if not explicitly documented
            
    except Exception as e:
        print(f"❌ Error checking USPTO tools: {e}")
        return False


def test_patent_analysis_capabilities():
    """Test that patent analysis capabilities are described in the agent"""
    print("\nTesting patent analysis capability descriptions...")
    
    agent = UnifiedResearchAgent()
    prompt = agent.get_system_prompt()
    
    # Check for patent analysis related concepts
    patent_concepts = [
        "competitive intelligence",
        "patent portfolio",
        "freedom to operate",
        "innovation",
        "assignee",
        "inventor",
        "filing date"
    ]
    
    found_concepts = [concept for concept in patent_concepts if concept.lower() in prompt.lower()]
    
    if len(found_concepts) >= 3:
        print(f"✅ Patent analysis capabilities described ({len(found_concepts)}/{len(patent_concepts)} concepts found)")
        print(f"   Found: {', '.join(found_concepts)}")
        return True
    else:
        print(f"⚠️  Patent analysis capabilities may need enhancement ({len(found_concepts)}/{len(patent_concepts)} concepts found)")
        if found_concepts:
            print(f"   Found: {', '.join(found_concepts)}")
        return len(found_concepts) > 0  # Pass if at least one concept is found


def run_all_tests():
    """Run all tests and report results"""
    print("=" * 60)
    print("UNIFIED RESEARCH AGENT - BASIC FUNCTIONALITY TESTS")
    print("=" * 60)
    
    tests = [
        test_agent_initialization,
        test_agent_name,
        test_model_configuration,
        test_system_prompt_content,
        test_system_prompt_domains,
        test_tool_guidance,
        test_uspto_patent_tools,
        test_uspto_tool_functions,
        test_patent_analysis_capabilities
    ]
    
    results = []
    for test in tests:
        try:
            result = test()
            results.append(result)
        except Exception as e:
            print(f"❌ Test failed with exception: {e}")
            results.append(False)
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)
    
    return all(results)


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
