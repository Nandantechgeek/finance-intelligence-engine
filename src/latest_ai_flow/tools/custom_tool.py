"""
Backward compatibility module.

This module is deprecated. Use the following imports instead:
  from latest_ai_flow.tools.finance_tool import YFinanceTool
"""

# Re-export for backward compatibility
from latest_ai_flow.tools.finance_tool import YFinanceTool, FinanceDataInput

__all__ = ["YFinanceTool", "FinanceDataInput"]

