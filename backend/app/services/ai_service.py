import json
from typing import List, Dict, Any, Optional
from openai import OpenAI
from app.core.config import settings


class AIService:
    @staticmethod
    def _get_client() -> OpenAI:
        return OpenAI(api_key=settings.OPENAI_API_KEY)

    @classmethod
    def parse_rfp_structure_with_llm(cls, doc_text: str) -> List[Dict[str, Any]]:
        """
        Extracts key RFP sections (like Section C - Statement of Work, Section L - Instructions, etc.)
        from the introductory page text using OpenAI.
        """
        if not settings.OPENAI_API_KEY:
            # Fallback mock sections if no key is configured
            return [
                {"id": "sec_1", "title": "1.0 Executive Summary", "requirements": "Overview of proposal response"},
                {"id": "sec_2", "title": "2.0 Technical Approach", "requirements": "Explain how the work will be completed"},
                {"id": "sec_3", "title": "3.0 Past Performance", "requirements": "Provide details of three similar projects"},
                {"id": "sec_4", "title": "4.0 Price Proposal", "requirements": "Complete and submit cost spreadsheet"}
            ]

        client = cls._get_client()
        
        # Take first 8000 characters of the document where structural outlines/TOC usually reside
        sample_context = doc_text[:8000]

        prompt = f"""
Analyze the following text from the beginning of a Request for Proposal (RFP) document.
Identify the primary sections of the proposal response that the bidder must write.
Return the sections as a JSON object containing a list called "sections".
Each section should have:
- "id": a URL-friendly unique identifier (e.g. "section_1_executive_summary")
- "title": the exact or cleaned title of the section (e.g. "Section C: Statement of Work")
- "requirements": a summary of what must be addressed in this section based on the text.

RFP Text Sample:
---
{sample_context}
---

Return ONLY a valid JSON object matching the format:
{{
  "sections": [
    {{
      "id": "string",
      "title": "string",
      "requirements": "string"
    }}
  ]
}}
"""
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You are a professional government proposal manager and RFP structure parser."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            result = json.loads(response.choices[0].message.content)
            return result.get("sections", [])
        except Exception as e:
            # Fallback in case of API failure
            return [{"id": "error_fallback", "title": "Main Proposal Response", "requirements": "Fully address SOW details"}]

    @classmethod
    def generate_compliance_checklist(cls, doc_text: str) -> List[Dict[str, Any]]:
        """
        Extracts specific compliance instructions, rules, or requirements from the RFP text.
        """
        if not settings.OPENAI_API_KEY:
            # Fallback mock items
            return [
                {"requirement_code": "REQ-01", "description": "Provide resumes for key personnel including Project Manager.", "mandatory": True},
                {"requirement_code": "REQ-02", "description": "Demonstrate a minimum of 5 years experience in cloud migration.", "mandatory": True},
                {"requirement_code": "REQ-03", "description": "Include a Quality Assurance Plan as an appendix.", "mandatory": False}
            ]

        client = cls._get_client()
        # Look at both beginning and end of the document where submission instructions (Section L, Section M) usually sit.
        # We sample up to 10,000 characters from the document to avoid context overflow.
        sample_context = doc_text[:5000] + "\n...[text omitted]...\n" + doc_text[-5000:] if len(doc_text) > 10000 else doc_text

        prompt = f"""
Examine the following RFP text and extract explicit compliance instructions, rules, submission constraints, or requirements that the bidder must follow.
Look for format limits, required attachments, certification requirements, experience limits, or key personnel constraints.
Return the items as a JSON object containing a list called "checklist".
Each item should have:
- "requirement_code": a short code (e.g. "RFP-L.1" or "C-01")
- "description": a clear explanation of what is required.
- "mandatory": boolean indicating if it is a mandatory/pass-fail constraint.

RFP Text:
---
{sample_context}
---

Return ONLY a valid JSON object matching the format:
{{
  "checklist": [
    {{
      "requirement_code": "string",
      "description": "string",
      "mandatory": true
    }}
  ]
}}
"""
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You are a rigid government procurement compliance auditor."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            result = json.loads(response.choices[0].message.content)
            return result.get("checklist", [])
        except Exception:
            return []

    @classmethod
    def generate_proposal_section(
        cls,
        rfp_title: str,
        section_title: str,
        section_requirements: str,
        kb_chunks: List[str],
        additional_context: Optional[str] = None
    ) -> str:
        """
        Drafts a response to a specific RFP section using RAG (Knowledge Base context chunks).
        """
        if not settings.OPENAI_API_KEY:
            try:
                from app.services.proposal_generator import ProposalGeneratorService
                import os
                mistral_key = os.getenv("MISTRAL_API_KEY", "") or "t2KDmFhJIpy6gn9ydS4RfQA6KDdNJ3ZL"
                if mistral_key:
                    generator = ProposalGeneratorService(api_key=mistral_key)
                    context_text = "\n\n".join([f"Context Chunk {i+1}:\n{chunk}" for i, chunk in enumerate(kb_chunks)])
                    system_prompt = "You are a professional proposal writer specialized in government proposals."
                    user_prompt = f"""
You are an expert grant writer and RFP proposal generator.
Your goal is to write a highly professional, persuasive, and technically accurate proposal section that addresses the requirements of the RFP.

RFP TITLE: {rfp_title}
SECTION TO WRITE: {section_title}
SECTION REQUIREMENTS: {section_requirements}

Here are snippets from the company's Knowledge Base (case studies, past proposals, capabilities):
===
{context_text}
===

Additional User Instructions:
{additional_context or "None provided."}

Guidelines:
- Write in a highly professional, confident, and direct tone.
- Incorporate specific facts, methodologies, and evidence from the Knowledge Base context where relevant.
- Do not make up facts, numbers, or project names that are not in the context.
- Use clear Markdown formatting with headers, bullet points, and tables where appropriate.
- Fully address the section requirements.

Draft Content:
"""
                    return generator._call_mistral(system_prompt, user_prompt)
            except Exception as e:
                print(f"Mistral fallback generation failed: {e}")
            
            return f"### {section_title}\n\n[Mock generated response for {section_title} based on requirements: {section_requirements}]"

        client = cls._get_client()
        
        context_text = "\n\n".join([f"Context Chunk {i+1}:\n{chunk}" for i, chunk in enumerate(kb_chunks)])
        
        prompt = f"""
You are an expert grant writer and RFP proposal generator.
Your goal is to write a highly professional, persuasive, and technically accurate proposal section that addresses the requirements of the RFP.

RFP TITLE: {rfp_title}
SECTION TO WRITE: {section_title}
SECTION REQUIREMENTS: {section_requirements}

Here are snippets from the company's Knowledge Base (case studies, past proposals, capabilities):
===
{context_text}
===

Additional User Instructions:
{additional_context or "None provided."}

Guidelines:
- Write in a highly professional, confident, and direct tone.
- Incorporate specific facts, methodologies, and evidence from the Knowledge Base context where relevant.
- Do not make up facts, numbers, or project names that are not in the context.
- Use clear Markdown formatting with headers, bullet points, and tables where appropriate.
- Fully address the section requirements.

Draft Content:
"""
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You are a professional proposal writer specialized in government proposals."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.5
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Error generating section: {str(e)}"

    @classmethod
    def verify_proposal_compliance(cls, proposal_text: str, compliance_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Audits proposal draft text against a set of compliance items.
        Returns evaluation statuses and remediation tips.
        """
        if not settings.OPENAI_API_KEY:
            # Mock evaluation
            return [
                {
                    "requirement_code": item.get("requirement_code"),
                    "description": item.get("description"),
                    "status": "met" if i % 2 == 0 else "partial",
                    "remediation_suggestion": "Ensure the document specifies the CV of the Project Manager." if i % 2 != 0 else None
                }
                for i, item in enumerate(compliance_items)
            ]

        client = cls._get_client()
        
        checklist_str = json.dumps(compliance_items, indent=2)
        
        prompt = f"""
You are a government contract compliance auditor.
Audit the following drafted proposal text against the list of compliance requirements.
For each requirement, determine if the proposal text completely meets it, partially meets it, or fails/does not address it.
Provide remediation suggestions for any requirements not fully met.

Compliance Requirements:
{checklist_str}

Proposal Draft Content:
---
{proposal_text[:30000]} # Limit to first 30k characters for audit
---

Return the audit results as a JSON object containing a list called "results".
Each result must match the format:
{{
  "results": [
    {{
      "requirement_code": "string",
      "status": "met" | "partial" | "failed",
      "remediation_suggestion": "string or null if met"
    }}
  ]
}}
"""
        try:
            response = client.chat.completions.create(
                model="gpt-4o",
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "You are an meticulous government proposal auditor checking RFP compliance."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            result = json.loads(response.choices[0].message.content)
            return result.get("results", [])
        except Exception:
            return []
