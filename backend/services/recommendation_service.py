"""
Policy Recommendation Domain Service.
Implements rule-based financial suitability matching evaluating client demographics,
income thresholds, and occupation against banking policy eligibility criteria.
"""
from datetime import date
from database.db_connection import get_db_cursor
from database.db_queries import FIND_CLIENT_BY_ID

def get_client_recommendations(client_id: int) -> tuple[bool, list | str, int]:
    """
    Generate personalized policy suggestions matching client profile:
    - Calculates match score (0-100%)
    - Provides transparent matching rationale
    """
    try:
        with get_db_cursor(commit=False) as cursor:
            # 1. Fetch Client Profile
            cursor.execute(FIND_CLIENT_BY_ID, (client_id,))
            client = cursor.fetchone()
            if not client:
                return False, "Client profile not found.", 404

            income = float(client.get('annual_income') or 0.0)
            occupation = client.get('occupation') or 'Salaried Professional'

            # 2. Fetch Active Policies
            cursor.execute(
                """
                SELECT p.policy_id, p.bank_id, p.policy_name, p.policy_code, p.policy_type,
                       p.description, p.benefits, p.eligibility, p.terms_conditions,
                       p.min_investment, p.max_investment, p.interest_rate, p.tenure_months,
                       b.bank_name, b.bank_code,
                       COALESCE(ROUND(AVG(r.score), 1), 0.0) AS average_rating
                FROM policies p
                JOIN banks b ON p.bank_id = b.bank_id
                LEFT JOIN ratings r ON p.policy_id = r.policy_id
                WHERE p.status = 'active'
                GROUP BY p.policy_id, b.bank_id;
                """
            )
            policies = cursor.fetchall()

        recommendations = []

        for p in policies:
            p_type = p['policy_type']
            rate = float(p['interest_rate'])
            min_inv = float(p['min_investment'])
            match_score = 70  # Baseline eligibility
            reasons = []

            # Rule 1: Occupation Alignment
            if "Student" in occupation and p_type == "Education Loan":
                match_score += 25
                reasons.append("Directly tailored for university admission and student academic advancement.")
            elif "Senior Citizen" in occupation and ("Senior" in p['policy_name'] or p_type == "Fixed Deposit"):
                match_score += 25
                reasons.append("Eligible for preferential senior citizen interest yield premiums (+0.50%).")
            elif "Salaried" in occupation and p_type in ["Home Loan", "Personal Loan"]:
                match_score += 20
                reasons.append("Verified regular monthly salary profile unlocks instant underwriting approvals.")
            elif "Self-Employed" in occupation and p_type in ["Home Loan", "Savings Account"]:
                match_score += 15
                reasons.append("Flexible margin money terms accommodate business cashflow profiles.")

            # Rule 2: Income Threshold Compatibility
            if income >= 1200000:
                if p_type in ["Home Loan", "Fixed Deposit", "Savings Account"]:
                    match_score += 10
                    reasons.append(f"Your declared income of ₹{income:,.0f} meets premier lending credit criteria.")
            elif income >= 500000:
                if min_inv <= 500000:
                    match_score += 5
                    reasons.append("Affordable principal and entry-level investment thresholds.")

            # Rule 3: Competitive Rate Benefit
            if p_type in ["Home Loan", "Vehicle Loan"] and rate <= 8.60:
                match_score += 5
                reasons.append(f"Highly competitive lending rate ({rate}% p.a.) linked to repo rate benchmarks.")
            elif p_type == "Fixed Deposit" and rate >= 7.0:
                match_score += 5
                reasons.append(f"Above-average compounding deposit yield of {rate}% p.a.")

            # Cap match score at 98%
            match_score = min(match_score, 98)

            p_dict = dict(p)
            p_dict['match_score'] = match_score
            p_dict['match_reason'] = " ".join(reasons) if reasons else "Meets standard retail customer eligibility criteria."
            recommendations.append(p_dict)

        # Sort recommendations by match score descending
        recommendations.sort(key=lambda x: x['match_score'], reverse=True)

        return True, recommendations, 200

    except Exception as e:
        return False, f"Recommendation algorithm failed: {str(e)}", 500
