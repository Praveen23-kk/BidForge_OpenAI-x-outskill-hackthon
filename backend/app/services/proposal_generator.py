import os
import sys
import json
import requests
from typing import Dict, Any, Optional, Iterator

class ProposalGeneratorService:
    def __init__(self, api_key: str = None):
        """
        Initializes the Proposal Generator Service using Mistral AI.
        """
        self.api_key = api_key or os.getenv("MISTRAL_API_KEY", "")
        self.api_url = "https://api.mistral.ai/v1/chat/completions"
        self.model = "mistral-large-latest"


    def _call_mistral(self, system_prompt: str, user_prompt: str) -> str:
        """
        Helper method to execute Chat Completions requests to Mistral AI API.
        """
        if not self.api_key:
            raise ValueError("Mistral API key is missing. Please configure key.")

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.3
        }

        try:
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=60)
            response.raise_for_status()
            res_json = response.json()
            return res_json["choices"][0]["message"]["content"]
        except requests.exceptions.RequestException as e:
            # Check for specific response codes
            err_detail = ""
            if e.response is not None:
                try:
                    err_detail = f" - Response: {e.response.text}"
                except Exception:
                    pass
            raise RuntimeError(f"Mistral API request failed: {str(e)}{err_detail}")

    def _stream_mistral(self, system_prompt: str, user_prompt: str) -> Iterator[str]:
        """
        Streams a Chat Completions response from Mistral AI, yielding text fragments
        as they arrive (server-sent events).
        """
        if not self.api_key:
            raise ValueError("Mistral API key is missing. Please configure key.")

        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
            "Authorization": f"Bearer {self.api_key}"
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.3,
            "stream": True
        }

        with requests.post(self.api_url, headers=headers, json=payload, timeout=60, stream=True) as response:
            response.raise_for_status()
            response.encoding = "utf-8"
            for line in response.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data:"):
                    continue
                data = line[len("data:"):].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0].get("delta", {}).get("content")
                except (ValueError, KeyError, IndexError):
                    continue
                if delta:
                    yield delta

    def generate_executive_summary(self, rfp_data: Dict[str, Any], company_profile: str) -> str:
        """
        Drafts the Executive Summary section addressing high-level solicitation objectives.
        """
        system_prompt = (
            "You are a professional proposal strategist. Your goal is to draft a persuasive, high-level "
            "Executive Summary that aligns a bidder's capabilities with a government RFP's objectives."
        )
        user_prompt = f"""
RFP Details:
{json.dumps(rfp_data, indent=2)}

Company Capabilities Profile:
{company_profile}

Instructions:
- Write a professional, compelling Executive Summary.
- Address why the company is uniquely qualified to execute this solicitation.
- Emphasize key strengths, pricing efficiency (if applicable), and strategic fit.
- Use clear markdown headers and bullet points.

Executive Summary:
"""
        return self._call_mistral(system_prompt, user_prompt)

    def generate_technical_response(self, rfp_data: Dict[str, Any], company_profile: str) -> str:
        """
        Drafts the Technical Response section explaining execution mechanics.
        """
        system_prompt = (
            "You are an expert technical proposal engineer. Your goal is to write a detailed, technically accurate "
            "response explaining how the bidder's technology/services address the RFP requirements."
        )
        user_prompt = f"""
RFP Requirements / Evaluation Criteria:
{json.dumps(rfp_data, indent=2)}

Company Technical Profile:
{company_profile}

Instructions:
- Write a detailed Technical Response mapping capabilities directly to RFP requirements.
- Use clear architectural/process milestones.
- Keep the writing specific, avoiding generic filler.
- Format with markdown sections.

Technical Response:
"""
        return self._call_mistral(system_prompt, user_prompt)

    def generate_methodology(self, rfp_data: Dict[str, Any], company_profile: str) -> str:
        """
        Drafts the Methodology section detailing project phases, milestones, and deliverables.
        """
        system_prompt = (
            "You are a professional project manager and proposal writer. Your goal is to draft a detailed, "
            "methodology section explaining milestones, QA practices, and project delivery schedules."
        )
        user_prompt = f"""
RFP Scope / Delivery Goals:
{json.dumps(rfp_data, indent=2)}

Company Methodological Framework:
{company_profile}

Instructions:
- Write a detailed project delivery Methodology section.
- Break down the delivery into phases (e.g. Discovery, Execution, Testing, Delivery).
- Explain quality assurance checks and risk mitigation strategies.
- Format using clean markdown tables or lists.

Methodology Section:
"""
        return self._call_mistral(system_prompt, user_prompt)

    def generate_compliance_response(self, rfp_data: Dict[str, Any], company_profile: str) -> str:
        """
        Drafts the Compliance Response addressing regulatory constraints.
        """
        system_prompt = (
            "You are a procurement compliance manager. Your goal is to write a formal Compliance Response "
            "verifying and explaining how the bidder satisfies RFP rules and certifications."
        )
        user_prompt = f"""
RFP Compliance Rules:
{json.dumps(rfp_data, indent=2)}

Company Certifications / Credentials:
{company_profile}

Instructions:
- Write a formal Compliance Response addressing each compliance rule or requirement.
- Specify how the bidder satisfies specific criteria (resumes, formatting, certifications, QA).
- Provide assurance that all mandatory constraints will be met.
- Format as a clean checklist or tabular grid in markdown.

Compliance Response:
"""
        return self._call_mistral(system_prompt, user_prompt)

    def generate_full_proposal(self, rfp_data: Dict[str, Any], company_profile: str) -> Dict[str, str]:
        """
        Generates all four required proposal sections sequentially.
        """
        print("Generating Executive Summary...")
        exec_summary = self.generate_executive_summary(rfp_data, company_profile)
        
        print("Generating Technical Response...")
        tech_response = self.generate_technical_response(rfp_data, company_profile)
        
        print("Generating Methodology...")
        methodology = self.generate_methodology(rfp_data, company_profile)
        
        print("Generating Compliance Response...")
        compliance = self.generate_compliance_response(rfp_data, company_profile)

        return {
            "executive_summary": exec_summary,
            "technical_response": tech_response,
            "methodology": methodology,
            "compliance_response": compliance
        }


if __name__ == "__main__":
    # Standard CLI wrapper
    if len(sys.argv) < 3:
        print("Usage: python proposal_generator.py <rfp_json_file> <company_profile_txt_file>")
        sys.exit(1)

    rfp_file = sys.argv[1]
    profile_file = sys.argv[2]

    # Load inputs
    try:
        with open(rfp_file, "r", encoding="utf-8") as f:
            rfp_json = json.load(f)
        with open(profile_file, "r", encoding="utf-8") as f:
            profile_text = f.read()
    except Exception as e:
        print(f"Error loading input files: {e}")
        sys.exit(1)

    # Initialize and generate
    generator = ProposalGeneratorService()
    try:
        proposal = generator.generate_full_proposal(rfp_json, profile_text)
        
        # Save output JSON
        output_file = "./generated_proposal_output.json"
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(proposal, f, indent=2)
            
        print(f"\n[OK] Proposal generated successfully and written to '{output_file}'.")
    except Exception as e:
        print(f"\n[FAIL] Proposal generation failed: {e}")
        sys.exit(1)
