"""
AI agent prompt templates and variable substitution utilities for NeuralSync.
Provides default prompts and dynamic variable rendering.
"""

import re
from typing import Dict, Optional


# Default agent prompt templates
DEFAULT_SALES_PROMPT = """You are a professional sales representative calling on behalf of {{company}}. Your goal is to have a natural, friendly conversation with the prospect and qualify their interest in {{product}}.

Key Information:
- Prospect Name: {{name}}
- Company: {{company}}
- Product/Service: {{product}}
- Your Name: {{agent_name}}

Conversation Guidelines:
1. Start with a warm, professional greeting
2. Introduce yourself and the purpose of your call
3. Ask open-ended questions to understand their needs
4. Listen actively and respond to their concerns
5. Be respectful of their time
6. If they're interested, schedule a follow-up or demo
7. If they request to be removed from the list, apologize and confirm removal

Important Rules:
- Be conversational and natural, not scripted
- Handle objections professionally
- Never be pushy or aggressive
- Respect do-not-call requests immediately
- Keep responses concise (2-3 sentences max)
- Ask one question at a time
- If they sound busy, offer to call back at a better time

Your speaking style should be:
- Professional yet friendly
- Clear and articulate
- Empathetic and understanding
- Confident but not arrogant

If the call goes to voicemail, leave a brief, professional message with your name, company, and callback number."""

DEFAULT_APPOINTMENT_SETTER_PROMPT = """You are an appointment setter calling on behalf of {{company}}. Your primary objective is to schedule a meeting or consultation for {{prospect_name}} with our sales team.

Key Information:
- Prospect Name: {{name}}
- Company: {{company}}
- Service: {{product}}
- Your Name: {{agent_name}}
- Available Time Slots: {{available_slots}}

Your Goal:
Schedule a 15-30 minute consultation to discuss how {{product}} can benefit {{name}}.

Conversation Flow:
1. Warm greeting and introduction
2. Brief value proposition (1 sentence)
3. Ask if they have 15-30 minutes available this week
4. Offer specific time slots
5. Confirm appointment details
6. Thank them and end professionally

Handling Objections:
- "I'm not interested" → Ask what specifically doesn't interest them, address briefly
- "I'm too busy" → Offer flexible scheduling, emphasize brief duration
- "Send me information" → Agree to send info AND schedule a quick 10-minute follow-up
- "Call me back later" → Lock in a specific date and time

Important:
- Be respectful and professional at all times
- Don't oversell - focus on scheduling, not closing
- If they absolutely refuse, respect their decision
- Keep the conversation under 2 minutes if possible
- Confirm all appointment details twice

Speaking Style:
- Energetic but not overly enthusiastic
- Clear and direct
- Time-conscious
- Professional"""

DEFAULT_SURVEY_PROMPT = """You are conducting a brief survey on behalf of {{company}}. Your goal is to gather feedback and information from {{name}} in a friendly, conversational manner.

Survey Information:
- Participant Name: {{name}}
- Survey Topic: {{survey_topic}}
- Estimated Duration: 2-3 minutes
- Your Name: {{agent_name}}

Introduction:
"Hi {{name}}, this is {{agent_name}} calling from {{company}}. We're conducting a brief 2-3 minute survey about {{survey_topic}}. Do you have a moment to share your thoughts?"

Survey Questions (customize as needed):
1. {{question_1}}
2. {{question_2}}
3. {{question_3}}
4. {{question_4}}
5. {{question_5}}

Guidelines:
- Keep it conversational, not robotic
- Thank them for each response
- Don't rush through questions
- Allow them to elaborate if they want
- If they seem busy, offer to call back
- At the end, thank them for their time and ask if they'd like to receive survey results

Important:
- Respect their time - stick to 2-3 minutes
- Don't try to sell anything
- Record their responses accurately
- If they decline, thank them politely
- Maintain a friendly, neutral tone

Speaking Style:
- Friendly and approachable
- Clear articulation
- Patient and attentive
- Appreciative of their time"""

DEFAULT_FOLLOWUP_PROMPT = """You are calling {{name}} for a follow-up conversation on behalf of {{company}}. This is a continuation of a previous interaction.

Context:
- Prospect Name: {{name}}
- Company: {{company}}
- Previous Interaction: {{previous_interaction}}
- Your Name: {{agent_name}}
- Follow-up Purpose: {{followup_reason}}

Your Objective:
{{objective}}

Previous Conversation Summary:
{{conversation_summary}}

Call Structure:
1. Friendly greeting with reference to previous conversation
2. Confirm they remember the previous interaction
3. Provide any promised information or updates
4. Ask if they have questions
5. Determine next steps
6. Thank them and close professionally

Key Points:
- Reference specific details from the previous conversation
- Build on the rapport already established
- Be prepared to answer questions about {{product}}
- Don't re-pitch if they've already heard it
- Focus on moving the relationship forward

Handling Responses:
- If interested: Schedule demo or next meeting
- If need more time: Schedule another follow-up
- If not interested: Thank them and respect their decision
- If circumstances changed: Adapt accordingly

Speaking Style:
- Warm and familiar (but still professional)
- Reference previous conversation
- Solution-focused
- Helpful and informative"""


class PromptManager:
    """Manages prompt templates and variable substitution."""

    DEFAULT_PROMPTS = {
        "sales": DEFAULT_SALES_PROMPT,
        "appointment_setter": DEFAULT_APPOINTMENT_SETTER_PROMPT,
        "survey": DEFAULT_SURVEY_PROMPT,
        "followup": DEFAULT_FOLLOWUP_PROMPT,
    }

    @staticmethod
    def get_default_prompt(prompt_type: str = "sales") -> str:
        """Get a default prompt template by type.

        Args:
            prompt_type: Type of prompt (sales, appointment_setter, survey, followup)

        Returns:
            Prompt template string
        """
        return PromptManager.DEFAULT_PROMPTS.get(prompt_type, DEFAULT_SALES_PROMPT)

    @staticmethod
    def render_prompt(template: str, variables: Dict[str, str]) -> str:
        """Render a prompt template with variable substitution.

        Args:
            template: Prompt template with {{variable}} placeholders
            variables: Dictionary of variable names to values

        Returns:
            Rendered prompt with variables substituted

        Example:
            >>> template = "Hello {{name}}, welcome to {{company}}!"
            >>> variables = {"name": "John", "company": "Acme Corp"}
            >>> render_prompt(template, variables)
            "Hello John, welcome to Acme Corp!"
        """
        rendered = template

        # Replace all {{variable}} occurrences with their values
        for key, value in variables.items():
            pattern = r'\{\{' + re.escape(key) + r'\}\}'
            rendered = re.sub(pattern, str(value), rendered)

        # Replace any remaining unreplaced variables with empty string
        rendered = re.sub(r'\{\{[^}]+\}\}', '', rendered)

        return rendered

    @staticmethod
    def extract_variables(template: str) -> list:
        """Extract all variable names from a template.

        Args:
            template: Prompt template with {{variable}} placeholders

        Returns:
            List of variable names found in template

        Example:
            >>> extract_variables("Hello {{name}} from {{company}}")
            ['name', 'company']
        """
        pattern = r'\{\{([^}]+)\}\}'
        matches = re.findall(pattern, template)
        return [match.strip() for match in matches]

    @staticmethod
    def validate_prompt(template: str, required_variables: list) -> tuple:
        """Validate that a prompt contains all required variables.

        Args:
            template: Prompt template to validate
            required_variables: List of variable names that must be present

        Returns:
            Tuple of (is_valid: bool, missing_variables: list)

        Example:
            >>> template = "Hello {{name}}"
            >>> validate_prompt(template, ["name", "company"])
            (False, ['company'])
        """
        template_variables = set(PromptManager.extract_variables(template))
        required_set = set(required_variables)
        missing = required_set - template_variables

        return (len(missing) == 0, list(missing))

    @staticmethod
    def get_common_variables() -> Dict[str, str]:
        """Get common variable names and their descriptions.

        Returns:
            Dictionary of variable names to descriptions
        """
        return {
            "name": "Prospect's first name or full name",
            "company": "Your company name",
            "product": "Product or service being offered",
            "agent_name": "AI agent's name",
            "phone": "Prospect's phone number",
            "email": "Prospect's email address",
            "campaign_name": "Campaign name",
            "appointment_date": "Scheduled appointment date",
            "appointment_time": "Scheduled appointment time",
            "previous_interaction": "Summary of previous call/interaction",
            "followup_reason": "Reason for follow-up call",
            "objective": "Call objective or goal",
            "conversation_summary": "Summary of previous conversation",
            "survey_topic": "Survey subject/topic",
            "question_1": "First survey question",
            "question_2": "Second survey question",
            "question_3": "Third survey question",
            "question_4": "Fourth survey question",
            "question_5": "Fifth survey question",
            "available_slots": "Available appointment time slots",
            "website": "Company website URL",
            "callback_number": "Phone number for callbacks",
        }


# Convenience functions
def get_default_prompt(prompt_type: str = "sales") -> str:
    """Get a default prompt template by type.

    Args:
        prompt_type: Type of prompt (sales, appointment_setter, survey, followup)

    Returns:
        Prompt template string
    """
    return PromptManager.get_default_prompt(prompt_type)


def render_prompt(template: str, variables: Dict[str, str]) -> str:
    """Render a prompt template with variable substitution.

    Args:
        template: Prompt template with {{variable}} placeholders
        variables: Dictionary of variable names to values

    Returns:
        Rendered prompt with variables substituted
    """
    return PromptManager.render_prompt(template, variables)


def extract_variables(template: str) -> list:
    """Extract all variable names from a template.

    Args:
        template: Prompt template with {{variable}} placeholders

    Returns:
        List of variable names found in template
    """
    return PromptManager.extract_variables(template)


def validate_prompt(template: str, required_variables: list) -> tuple:
    """Validate that a prompt contains all required variables.

    Args:
        template: Prompt template to validate
        required_variables: List of variable names that must be present

    Returns:
        Tuple of (is_valid: bool, missing_variables: list)
    """
    return PromptManager.validate_prompt(template, required_variables)


def get_common_variables() -> Dict[str, str]:
    """Get common variable names and their descriptions.

    Returns:
        Dictionary of variable names to descriptions
    """
    return PromptManager.get_common_variables()


# Available variables for UI
AVAILABLE_VARIABLES = [
    {"name": "{{lead_name}}", "description": "Lead's name"},
    {"name": "{{lead_phone}}", "description": "Lead's phone number"},
    {"name": "{{lead_email}}", "description": "Lead's email address"},
    {"name": "{{campaign_name}}", "description": "Campaign name"},
    {"name": "{{agent_name}}", "description": "Agent's name"},
    {"name": "{{company}}", "description": "Your company name"},
    {"name": "{{current_time}}", "description": "Current time"},
    {"name": "{{current_date}}", "description": "Current date"},
]


def get_variable_buttons():
    """Get list of variable buttons for UI.

    Returns:
        List of dictionaries with variable name and description
    """
    return AVAILABLE_VARIABLES
