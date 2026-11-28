import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


DECISION_COLORS = {
    "ALLOW": "#22C55E",
    "APPROVAL_REQUIRED": "#F59E0B",
    "DENY": "#EF4444"
}


def decision_donut(metrics):

    figure = go.Figure(
        data=[
            go.Pie(
                labels=[
                    "Allowed",
                    "Approval Required",
                    "Denied"
                ],
                values=[
                    metrics["allowed"],
                    metrics["approval_required"],
                    metrics["denied"]
                ],
                hole=0.72,
                marker={
                    "colors": [
                        "#22C55E",
                        "#F59E0B",
                        "#EF4444"
                    ]
                },
                textinfo="percent",
                sort=False
            )
        ]
    )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=320,
        margin=dict(
            l=15,
            r=15,
            t=15,
            b=15
        ),
        legend=dict(
            orientation="h",
            y=-0.15
        ),
        annotations=[
            dict(
                text=str(metrics["total"]),
                x=0.5,
                y=0.5,
                font=dict(size=30),
                showarrow=False
            )
        ]
    )

    return figure


def agent_activity_chart(activity):

    df = pd.DataFrame(activity)

    figure = px.bar(
        df,
        x="total",
        y="agent_id",
        orientation="h",
        text="total",
        color_discrete_sequence=["#38BDF8"]
    )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=320,
        xaxis_title="Requests",
        yaxis_title="Agent",
        margin=dict(
            l=15,
            r=15,
            t=15,
            b=15
        )
    )

    return figure


def governance_timeline(logs):

    df = pd.DataFrame(logs)

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        utc=True
    )

    df["date"] = df["timestamp"].dt.date

    daily = (
        df.groupby(
            ["date", "decision"]
        )
        .size()
        .reset_index(name="count")
    )

    figure = px.bar(
        daily,
        x="date",
        y="count",
        color="decision",
        color_discrete_map=DECISION_COLORS,
        barmode="stack"
    )

    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis_title="Date (UTC)",
        yaxis_title="Governance Requests",
        legend_title="Decision",
        height=320
    )

    return figure