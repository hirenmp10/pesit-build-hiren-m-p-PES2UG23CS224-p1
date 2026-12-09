"""Streamlit interface for the nightly delivery triage workflow."""

import streamlit as st

from triage import ATTEMPT_TIME_FORMAT, decide_shipments, load_attempts


def main() -> None:
    st.set_page_config(page_title="Failed Delivery Triage", layout="wide")
    st.title("Failed Delivery Triage")

    try:
        attempts = load_attempts()
    except (OSError, ValueError) as exc:
        st.error(f"Could not load the delivery attempts. {exc}")
        return

    decisions = decide_shipments(attempts)
    hubs = sorted({attempt.hub for attempt in attempts})
    selected_hub = st.selectbox("Hub", ["All Hubs", *hubs])
    visible = [
        decision for decision in decisions
        if selected_hub == "All Hubs" or decision.latest.hub == selected_hub
    ]

    if not visible:
        st.info("No unresolved shipments for this selection.")
        return

    st.dataframe(
        [
            {
                "Shipment ID": decision.latest.shipment_id,
                "Hub": decision.latest.hub,
                "Latest attempt": decision.latest.attempted_at.strftime(ATTEMPT_TIME_FORMAT),
                "Latest outcome": decision.latest.outcome,
                "Attempt count": decision.attempt_count,
                "Next action": decision.action,
                "Reason": decision.reason,
            }
            for decision in visible
        ],
        hide_index=True,
        width="stretch",
    )


if __name__ == "__main__":
    main()
