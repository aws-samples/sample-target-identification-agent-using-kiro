# USPTO Patent Search Tool - Migration Notice

## ⚠️ Migration in Progress

This standalone USPTO Patent Search Tool is being migrated to the **unified Database Gateway** for better integration and consistency with other biomedical database tools.

### Current Status

- **Standalone Version**: Still active and functional
- **New Integrated Version**: Available in Database Gateway as `query_uspto`
- **Timeline**: Standalone version will be deprecated after testing confirms new integration works correctly

### Using the New Integrated Version

The USPTO tool is now available through the Database Gateway with a simplified, flexible interface:

#### Tool Name
- `query_uspto` (single tool with flexible parameters)

#### Parameters

All parameters are optional - provide at least one:

- `prompt`: Natural language query (e.g., "Find patents for cancer drugs filed by Pfizer")
- `search_query`: General search query (e.g., "aspirin", "CRISPR gene editing")
- `drug_name`: Specific drug/compound name (e.g., "ibuprofen", "trastuzumab")
- `inventor_name`: Inventor name for tracking researcher portfolios
- `assignee_name`: Company/assignee name for competitive intelligence
- `start_date`: Start date for filing range (YYYY-MM-DD, use with end_date)
- `end_date`: End date for filing range (YYYY-MM-DD, use with start_date)
- `filing_days_in_past`: Filter to patents filed within last N days
- `limit`: Maximum results (default: 25, max: 100)

#### Example Queries

```python
# Drug search
query_uspto(drug_name="aspirin", limit=10)

# Inventor search
query_uspto(inventor_name="Smith", limit=5)

# Company/assignee search
query_uspto(assignee_name="Pfizer", limit=20)

# Date range search
query_uspto(
    search_query="cancer treatment",
    start_date="2023-01-01",
    end_date="2023-12-31"
)

# Recent patents
query_uspto(search_query="CRISPR", filing_days_in_past=90)

# Natural language
query_uspto(prompt="Find recent patents for monoclonal antibodies")
```

### Benefits of the Integrated Version

1. **Simplified Interface**: Single tool instead of 5 separate tools
2. **Flexible Parameters**: Combine multiple search criteria
3. **Consistent Pattern**: Same structure as other database tools (query_uniprot, query_chembl, etc.)
4. **Unified Gateway**: Access USPTO alongside 30+ other biomedical databases
5. **Better Maintenance**: Centralized code in database.py

### Migration Timeline

1. **Phase 1 (Current)**: Both versions running in parallel
2. **Phase 2**: Manual testing of integrated version
3. **Phase 3**: Update agents to use Database Gateway
4. **Phase 4**: Deprecate standalone version after verification
5. **Phase 5**: Remove standalone infrastructure

### Questions or Issues?

If you encounter any issues with the new integrated version, please:
1. Test with the standalone version to confirm expected behavior
2. Report discrepancies for investigation
3. Continue using standalone version until migration is complete

### Technical Details

**Standalone Version Location:**
- Lambda: `lib/stacks/backend/agentcore-tools/uspto-patent-search/`
- Tools: 5 separate tools (search_patents_by_drug_name, etc.)

**Integrated Version Location:**
- Lambda: `gateways/database/function/database.py` (query_uspto function)
- Gateway: Database Gateway (lib/stacks/backend/agentcore-database-gateway/)
- Tool: Single `query_uspto` tool with flexible parameters

---

**Last Updated**: January 2025
**Status**: Migration in Progress - Standalone version remains active
