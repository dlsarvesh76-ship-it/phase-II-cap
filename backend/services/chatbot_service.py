"""
AI Banking Chatbot Service.
Orchestrates context-aware policy explanations with a Primary External LLM Pipeline (Google Gemini)
and a robust, deterministic Offline NLP Fallback Pipeline.
Strictly enforces educational non-advisor disclaimers and safety boundaries.
"""
import re
from config import get_config
from database.db_connection import get_db_cursor
from database.db_queries import INSERT_CHATBOT_INTERACTION, GET_CLIENT_CHAT_HISTORY
from services.activity_service import log_user_activity
from utils.validators import sanitize_text
from utils.logger import logger

MANDATORY_DISCLAIMER = (
    "\n\n*Notice: This response is for educational and informational purposes based on registered banking terms. "
    "This system is not a certified financial advisor or legal counsel. The final financial commitment rests solely with the client.*"
)

def _fetch_policy_context(policy_id: int | None = None) -> tuple[dict | None, list]:
    """Retrieve detailed policy specifications for contextual grounding."""
    specific_policy = None
    all_policies_summary = []

    try:
        with get_db_cursor(commit=False) as cursor:
            if policy_id:
                cursor.execute(
                    """
                    SELECT p.policy_id, p.policy_name, p.policy_code, p.policy_type,
                           p.description, p.benefits, p.eligibility, p.terms_conditions,
                           p.interest_rate, p.tenure_months, p.min_investment, p.max_investment,
                           b.bank_name, b.bank_code
                    FROM policies p
                    JOIN banks b ON p.bank_id = b.bank_id
                    WHERE p.policy_id = %s;
                    """,
                    (policy_id,)
                )
                specific_policy = cursor.fetchone()

            cursor.execute(
                """
                SELECT p.policy_id, p.policy_name, p.policy_type, p.interest_rate, b.bank_name
                FROM policies p
                JOIN banks b ON p.bank_id = b.bank_id
                WHERE p.status = 'active'
                LIMIT 10;
                """
            )
            all_policies_summary = cursor.fetchall() or []
    except Exception as e:
        logger.warning(f"Could not fetch policy context for chatbot: {e}")

    return specific_policy, all_policies_summary


def _fallback_nlp_engine(query: str, policy: dict | None, summary: list) -> tuple[str, str, float]:
    """
    Intelligent, context-aware rule engine that queries database policies dynamically
    when external LLM is offline or unconfigured.
    """
    q_lower = query.lower()
    intent = "general_policy_query"
    confidence = 0.85

    # Case 1: Specific Policy Context is Active
    if policy:
        p_name = policy['policy_name']
        b_name = policy['bank_name']
        p_type = policy['policy_type']
        rate = policy['interest_rate']
        tenure = policy['tenure_months']

        if any(w in q_lower for w in ['benefit', 'feature', 'advantage', 'perk', 'offer']):
            intent = "policy_benefits"
            confidence = 0.94
            response = f"**Key Benefits of {p_name} ({b_name}):**\n\n{policy['benefits']}\n\nAdditionally, this product offers a contracted interest rate of {rate}% p.a. for tenures up to {tenure} months."

        elif any(w in q_lower for w in ['eligib', 'qualify', 'requirement', 'age', 'income', 'salary', 'who can']):
            intent = "policy_eligibility"
            confidence = 0.92
            response = f"**Eligibility Requirements for {p_name} ({b_name}):**\n\n{policy['eligibility']}\n\nPlease ensure your KYC documentation and declared income proofs align with these benchmarks."

        elif any(w in q_lower for w in ['interest', 'rate', 'roi', 'apr', 'yield', 'percentage']):
            intent = "policy_interest_rate"
            confidence = 0.95
            response = f"**Interest Rate & Tenure for {p_name} ({b_name}):**\n\n• Annual Interest Rate: **{rate}% p.a.**\n• Maximum Contract Tenure: **{tenure} Months** ({(tenure/12):.1f} Years)\n• Category: {p_type}\n\nActual applicable rates may fluctuate in accordance with RBI repo rate revisions."

        elif any(w in q_lower for w in ['term', 'fee', 'charge', 'penalty', 'foreclose', 'prepay', 'mortgage', 'fine']):
            intent = "policy_terms_and_fees"
            confidence = 0.93
            response = f"**Terms, Conditions & Fee Structure for {p_name}:**\n\n{policy['terms_conditions']}\n\nAlways verify the schedule of charges directly with {b_name} prior to final contract execution."

        else:
            intent = "policy_overview"
            confidence = 0.88
            response = (
                f"**Overview of {p_name} offered by {b_name}:**\n\n"
                f"{policy.get('description') or 'Comprehensive banking policy solution.'}\n\n"
                f"• Category: {p_type}\n"
                f"• Interest Rate: {rate}% p.a.\n"
                f"• Maximum Tenure: {tenure} Months\n\n"
                f"You can ask me specifically about its **benefits**, **eligibility criteria**, or **fee schedule**."
            )
        return response, intent, confidence

    # Case 2: Dynamic Database Query for Global Queries
    db_policies = []
    try:
        with get_db_cursor(commit=False) as cursor:
            # Check for Lowest Interest Rate query
            if any(w in q_lower for w in ['lowest', 'best rate', 'cheapest', 'min rate', 'minimum rate']):
                category_clause = ""
                cat_match = None
                if 'home' in q_lower:
                    cat_match = 'Home Loan'
                elif 'personal' in q_lower:
                    cat_match = 'Personal Loan'
                elif 'fd' in q_lower or 'deposit' in q_lower:
                    cat_match = 'Fixed Deposit'
                elif 'education' in q_lower:
                    cat_match = 'Education Loan'
                elif 'vehicle' in q_lower or 'car' in q_lower:
                    cat_match = 'Vehicle Loan'

                if cat_match:
                    cursor.execute(
                        "SELECT p.policy_name, p.interest_rate, p.tenure_months, b.bank_name "
                        "FROM policies p JOIN banks b ON p.bank_id = b.bank_id "
                        "WHERE p.status = 'active' AND p.policy_type = %s ORDER BY p.interest_rate ASC LIMIT 5;",
                        (cat_match,)
                    )
                    results = cursor.fetchall()
                    if results:
                        items = "\n".join([f"• **{r['policy_name']}** ({r['bank_name']}) — **{r['interest_rate']}% p.a.** (Tenure: {r['tenure_months']} Mo)" for r in results])
                        response = f"**Lowest Interest Rates for {cat_match}s:**\n\n{items}\n\nYou can compare full specifications in the **Browse Policies** section."
                        return response, "lowest_rate_query", 0.95

            # Search by Category (Home Loan, Personal Loan, Fixed Deposit, etc.)
            cat_target = None
            if 'home loan' in q_lower or 'home' in q_lower:
                cat_target = 'Home Loan'
            elif 'personal loan' in q_lower or 'personal' in q_lower:
                cat_target = 'Personal Loan'
            elif 'fixed deposit' in q_lower or 'fd' in q_lower or 'deposit' in q_lower:
                cat_target = 'Fixed Deposit'
            elif 'education loan' in q_lower or 'education' in q_lower or 'student' in q_lower:
                cat_target = 'Education Loan'
            elif 'vehicle loan' in q_lower or 'car loan' in q_lower or 'vehicle' in q_lower:
                cat_target = 'Vehicle Loan'
            elif 'savings' in q_lower:
                cat_target = 'Savings Account'

            if cat_target:
                cursor.execute(
                    "SELECT p.policy_name, p.interest_rate, p.tenure_months, b.bank_name, p.description "
                    "FROM policies p JOIN banks b ON p.bank_id = b.bank_id "
                    "WHERE p.status = 'active' AND p.policy_type = %s ORDER BY p.interest_rate ASC LIMIT 5;",
                    (cat_target,)
                )
                cat_results = cursor.fetchall()
                if cat_results:
                    items = "\n".join([f"• **{r['policy_name']}** ({r['bank_name']}) — **{r['interest_rate']}% p.a.**\n  _{r.get('description') or 'Verified bank product.'}_" for r in cat_results])
                    response = f"**Available {cat_target} Policies:**\n\n{items}"
                    return response, "category_query", 0.93

            # Search by Bank Name (HDFC, SBI, ICICI, Axis, Kotak)
            bank_target = None
            for b in ['hdfc', 'sbi', 'icici', 'axis', 'kotak']:
                if b in q_lower:
                    bank_target = b.upper()
                    break

            if bank_target:
                cursor.execute(
                    "SELECT p.policy_name, p.policy_type, p.interest_rate, b.bank_name "
                    "FROM policies p JOIN banks b ON p.bank_id = b.bank_id "
                    "WHERE p.status = 'active' AND (b.bank_code = %s OR b.bank_name LIKE %s) ORDER BY p.interest_rate ASC LIMIT 5;",
                    (bank_target, f"%{bank_target}%")
                )
                bank_results = cursor.fetchall()
                if bank_results:
                    items = "\n".join([f"• **{r['policy_name']}** ({r['policy_type']}) — **{r['interest_rate']}% p.a.**" for r in bank_results])
                    response = f"**Active Policies Offered by {bank_results[0]['bank_name']}:**\n\n{items}"
                    return response, "bank_query", 0.92

            # Keyword Search across policy names and descriptions
            cursor.execute(
                "SELECT p.policy_name, p.policy_type, p.interest_rate, b.bank_name, p.description "
                "FROM policies p JOIN banks b ON p.bank_id = b.bank_id "
                "WHERE p.status = 'active' AND (p.policy_name LIKE %s OR p.description LIKE %s OR p.benefits LIKE %s) LIMIT 5;",
                (f"%{query.strip()}%", f"%{query.strip()}%", f"%{query.strip()}%")
            )
            kw_results = cursor.fetchall()
            if kw_results:
                items = "\n".join([f"• **{r['policy_name']}** ({r['bank_name']}) — **{r['interest_rate']}% p.a.**\n  _{r.get('description') or ''}_" for r in kw_results])
                response = f"**Policies matching '{query}':**\n\n{items}"
                return response, "keyword_search_query", 0.90

    except Exception as err:
        logger.warning(f"Error executing chatbot fallback DB query: {err}")

    # Case 3: ChatGPT-like Conversational Guidance for General Queries
    if any(w in q_lower for w in ['document', 'proof', 'paperwork', 'kyc', 'require']):
        intent = "document_requirements"
        confidence = 0.92
        response = (
            "**Standard Document Checklist for Banking Applications:**\n\n"
            "1. **Identity & Address Proof (KYC):** Aadhaar Card, PAN Card, Passport, or Voter ID.\n"
            "2. **Income Verification:**\n"
            "   • Salaried: Latest 3 months' salary slips + Form 16 + 6 months' bank statements.\n"
            "   • Self-Employed: Last 2-3 years ITR with computation + Audited Balance Sheet.\n"
            "3. **Property/Collateral Documents (for Home/Vehicle Loans):** Title deeds, sale agreement, approved building plan, tax receipts.\n"
            "4. **Passport-size Photographs** & signed application form."
        )

    elif any(w in q_lower for w in ['emi', 'calculate', 'formula', 'monthly payment']):
        intent = "emi_calculation_guidance"
        confidence = 0.93
        response = (
            "**How Equated Monthly Installments (EMI) Are Calculated:**\n\n"
            "The standard EMI formula used by commercial banks is:\n\n"
            "**EMI = [P x R x (1+R)^N] / [(1+R)^N - 1]**\n\n"
            "• **P:** Principal Loan Amount\n"
            "• **R:** Monthly Interest Rate (Annual Rate / 12 / 100)\n"
            "• **N:** Tenure in Months\n\n"
            "**Key Tip:** Opting for a longer tenure reduces your monthly EMI burden, but increases the overall total interest paid over the life of the loan."
        )

    elif any(w in q_lower for w in ['tax', '80c', '80e', 'section']):
        intent = "tax_benefit_guidance"
        confidence = 0.91
        response = (
            "**Tax Benefits Available Under Registered Policies:**\n\n"
            "• **Home Loans (Section 80C & 24b):** Deductions up to Rs 1.5 Lakhs on principal repayment (Section 80C) and up to Rs 2 Lakhs on interest paid for self-occupied property (Section 24b).\n"
            "• **Education Loans (Section 80E):** Full deduction on total interest paid for higher education loans with no upper cap for up to 8 financial years.\n"
            "• **Fixed Deposits (5-Year Tax Saver):** Qualifies for Section 80C tax deduction up to Rs 1.5 Lakhs annually."
        )

    elif any(w in q_lower for w in ['cibil', 'credit score', 'eligib']):
        intent = "cibil_score_guidance"
        confidence = 0.90
        response = (
            "**Credit Score (CIBIL) Benchmark Guidelines:**\n\n"
            "• **750+ (Excellent):** Highest approval probability with concessional interest rates.\n"
            "• **700 - 749 (Good):** Standard approval terms across partner banks.\n"
            "• **Below 700:** May require co-applicant, lower loan-to-value ratio, or collateral guarantee.\n\n"
            "Maintaining clean repayment history and keeping credit utilization below 30% helps boost your CIBIL score."
        )

    elif any(w in q_lower for w in ['apply', 'process', 'how to get', 'steps']):
        intent = "application_process_guidance"
        confidence = 0.89
        response = (
            "**Step-by-Step Policy Application & Enrollment Process:**\n\n"
            "1. **Explore Catalog:** Search policies on our platform and compare interest rates & tenure options.\n"
            "2. **Select & Request:** Click **'Select'** on your chosen policy and submit your application notes.\n"
            "3. **Bank Contact:** An authorized staff representative from the partner bank will contact you to verify details.\n"
            "4. **Document Submission:** Submit required KYC & income proofs.\n"
            "5. **Sanction & Disbursal:** Upon credit verification, loan sanction or account setup is executed."
        )

    elif any(w in q_lower for w in ['compare', 'difference', 'vs', 'better']):
        intent = "comparative_guidance"
        confidence = 0.87
        response = (
            "When evaluating and comparing banking policies, we recommend analyzing:\n\n"
            "1. **Effective Annual Percentage Rate (APR)** vs. Nominal Rate.\n"
            "2. **Prepayment and Foreclosure Penalty Clauses**.\n"
            "3. **Processing and Documentation Fees**.\n"
            "4. **Moratorium Buffers** (specifically for Education Loans).\n\n"
            "You can select up to 4 policies in our **Policy Comparison Matrix** to view their specifications side-by-side."
        )
    else:
        intent = "catalog_discovery"
        confidence = 0.85
        items = "\n".join([f"• **{p['policy_name']}** ({p['bank_name']}) — {p['policy_type']} at {p['interest_rate']}% p.a." for p in summary[:6]])
        response = (
            f"Hello! I am your AI Banking Policy Assistant. Here are active registered policies available on the platform:\n\n{items}\n\n"
            "Feel free to ask me any question about **Home Loans**, **Personal Loans**, **Fixed Deposits**, **Documents Required**, **EMI Calculation**, **CIBIL Score**, or specific bank rates!"
        )

    return response, intent, confidence


def ask_policy_chatbot(query: str, client_id: int | None = None, policy_id: int | None = None) -> tuple[bool, dict | str, int]:
    """
    Process client inquiry through AI pipeline:
    1. Retrieve database policy context
    2. Try Google Gemini API if configured
    3. Gracefully failover to deterministic NLP engine
    4. Attach mandatory regulatory disclaimer
    5. Persist interaction into chatbot_interactions
    """
    query = sanitize_text(query)
    if not query:
        return False, "Query cannot be empty.", 400

    policy_context, summary_context = _fetch_policy_context(policy_id)

    response_text = ""
    intent = "general_policy_query"
    confidence = 0.85
    engine_used = "deterministic_fallback_engine"

    # Attempt Google Gemini LLM API if key is configured
    cfg = get_config()
    api_key = cfg.AI_API_KEY or cfg.GEMINI_API_KEY
    if api_key and api_key.strip():
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')

            # Build grounded prompt
            if policy_context:
                context_str = (
                    f"Target Policy: {policy_context['policy_name']} by {policy_context['bank_name']}\n"
                    f"Category: {policy_context['policy_type']}, Interest Rate: {policy_context['interest_rate']}%, Tenure: {policy_context['tenure_months']} months.\n"
                    f"Benefits: {policy_context['benefits']}\n"
                    f"Eligibility: {policy_context['eligibility']}\n"
                    f"Terms: {policy_context['terms_conditions']}\n"
                )
            else:
                context_str = f"Available Policies Summary: {str(summary_context[:5])}"

            system_prompt = (
                "You are an objective Banking Policy Explainer for Indian retail banking clients. "
                "Answer the client's inquiry strictly based on the policy context provided below. "
                "Do NOT give certified financial investment advice. Do NOT promise returns. "
                "If information is missing, state clearly that it is not documented in the registered terms.\n\n"
                f"Context:\n{context_str}\n\nClient Query: {query}"
            )

            result = model.generate_content(system_prompt)
            if result and result.text:
                response_text = result.text.strip()
                intent = "llm_grounded_response"
                confidence = 0.96
                engine_used = "google_gemini_api"
        except Exception as api_err:
            logger.info(f"Gemini API failover to deterministic engine: {api_err}")

    # Fallback to deterministic NLP if Gemini is unavailable or not configured
    if not response_text:
        response_text, intent, confidence = _fallback_nlp_engine(query, policy_context, summary_context)

    # Append mandatory non-advisor regulatory disclaimer
    final_response = f"{response_text}{MANDATORY_DISCLAIMER}"

    # Persist interaction into database
    interaction_id = None
    try:
        with get_db_cursor(commit=True) as cursor:
            cursor.execute(
                INSERT_CHATBOT_INTERACTION,
                (client_id, policy_id, query, final_response, query, final_response, intent, confidence)
            )
            interaction_id = cursor.lastrowid

        if client_id:
            log_user_activity('client', client_id, 'CHATBOT_INQUIRY', f"Client queried AI assistant (Intent: {intent})")

    except Exception as db_err:
        logger.warning(f"Could not persist chatbot interaction: {db_err}")

    payload = {
        "interaction_id": interaction_id,
        "query": query,
        "response": final_response,
        "intent_detected": intent,
        "confidence_score": confidence,
        "engine_used": engine_used,
        "policy_id": policy_id
    }

    return True, payload, 200


def get_client_chat_history(client_id: int, limit: int = 25) -> tuple[bool, list | str, int]:
    """Retrieve historical AI conversation exchanges for the client."""
    try:
        with get_db_cursor(commit=False) as cursor:
            cursor.execute(GET_CLIENT_CHAT_HISTORY, (client_id, limit))
            history = cursor.fetchall()
        return True, history, 200
    except Exception as e:
        return False, f"Could not load conversation history: {str(e)}", 500
