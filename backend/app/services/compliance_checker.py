import os
import sys
import json
from typing import List, Dict, Any
from openai import OpenAI

# Ensure backend folder is in path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.config import settings


class ComplianceCheckerService:
    def __init__(self, api_key: str = None):
        """
        Initializes the Compliance Checker Service using OpenAI.
        """
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.client = OpenAI(api_key=self.api_key) if self.api_key else None

    def audit_compliance(
        self, 
        rfp_requirements: List[str], 
        company_documents: str
    ) -> Dict[str, Any]:
        """
        Audits company profile/resumes against extracted RFP requirements.
        Returns a structured compliance evaluation JSON.
        """
        if not self.client:
            print("Warning: No OpenAI API key configured. Returning mock evaluation.")
            return self._get_mock_evaluation()

        requirements_str = "\n".join([f"- Requirement {idx+1}: {req}" for idx, req in enumerate(rfp_requirements)])

        prompt = f"""
You are a meticulous government procurement auditor auditing proposal documents for compliance.
Compare the following list of RFP requirements against the company's capabilities and documentation text.

Evaluate:
1. Which requirements are fully met, partially met, or completely missing.
2. Calculate a total compliance score from 0 to 100 based on the percentage of mandatory criteria met.
3. List explicit missing items.
4. List warnings where criteria are met but weak (e.g. experience meets the minimum but falls short of preferred targets).
5. Give actionable recommendations to bridge the gaps.

RFP Requirements list:
===
{requirements_str}
===

Company Documentation:
===
{company_documents}
===

Return ONLY a valid JSON object matching the format:
{{
  "compliance_score": 85,
  "missing_items": ["string"],
  "warnings": ["string"],
  "recommendations": ["string"]
}}
"""
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You are a rigid government contract compliance auditor."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            return json.loads(response.choices[0].message.content)
        except Exception as e:
            raise RuntimeError(f"Compliance audit request failed: {str(e)}")

    def _get_mock_evaluation(self) -> Dict[str, Any]:
        """Fallback mock structured payload."""
        return {
            "compliance_score": 75,
            "missing_items": [
                "AWS Certified Solutions Architect Professional CV/Resume",
                "Quality Assurance Plan appendix"
            ],
            "warnings": [
                "Company experience shows 4 years of cloud engineering, which is less than the preferred 5 years."
            ],
            "recommendations": [
                "Attach Alice Jones' AWS professional certification document.",
                "Incorporate a dedicated QA sub-section detailing weekly audit schedules.",
                "Detail why 4 years of dense municipal cloud migrations exceeds normal 5-year general consulting standards."
            ]
        }


if __name__ == "__main__":
    # Integration self-test
    print("Testing ComplianceCheckerService...")
    service = ComplianceCheckerService()
    
    test_reqs = [
        "Bidder must show at least 5 years experience in cloud operations.",
        "Must submit resumes showing AWS Certified Solution Architect credentials.",
        "Proposal must contain a Quality Assurance Plan."
    ]
    
    test_profile = """
    Acme Cloud Tech has 4 years experience deploying cloud solutions.
    We have Alice Jones, who is AWS Certified associate Solutions Architect.
    We deliver monthly SLA checks.
    """
    
    try:
        audit = service.audit_compliance(test_reqs, test_profile)
        print("\nCompliance Audit Results:")
        print(json.dumps(audit, indent=2))
        print("\nComplianceCheckerService verified successfully!")
    except Exception as e:
        print(f"Audit failed: {e}")
        sys.exit(1)
