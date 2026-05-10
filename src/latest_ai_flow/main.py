from pydantic import BaseModel

from crewai.flow import Flow, listen, start

from latest_ai_flow.crews.content_crew.content_crew import ResearchCrew

HARDCODED_RECIPIENT_NAME = "Amit Desai"


class ResearchFlowState(BaseModel):
    topic: str = ""
    recipient_name: str = ""
    report: str = ""


def format_report(report: str, recipient_name: str) -> str:
    import re

    recipient_name = recipient_name.strip()
    greeting = f"Dear {recipient_name},\n\n" if recipient_name else ""

    report = re.sub(
        r"(?im)^.*(?:recipient name|your name|im_start).*$(?:\n)?",
        "",
        report,
    ).strip()
    report = re.sub(r"\n{3,}", "\n\n", report)

    closing = "Thank you for your time and consideration."
    if report.endswith(closing):
        return greeting + report

    return greeting + report + "\n\n" + closing


class LatestAiFlow(Flow[ResearchFlowState]):

    @start()
    def prepare_topic(self):
        # Use a custom recipient name only if one is provided.
        # If no name is supplied, the report will omit a personalized greeting.
        self.state.topic = "Fast growing non banking finance companies listed in India in 2025 and 2026"
        print(f"Topic: {self.state.topic}")
        print(f"Recipient: {self.state.recipient_name or 'None'}")

    @listen(prepare_topic)
    def run_research(self):
        result = ResearchCrew().crew().kickoff(
            inputs={"topic": self.state.topic}
        )
        self.state.report = format_report(result.raw, self.state.recipient_name)
        with open("output/report.md", "w", encoding="utf-8") as f:
            f.write(self.state.report)

        print("Research crew finished.")

    @listen(run_research)
    def summarize(self):
        print("Report path: output/report.md")


def kickoff(recipient_name: str | None = None):
    inputs = {}
    if recipient_name:
        inputs["recipient_name"] = recipient_name

    # If no recipient_name is supplied, the report will not include a personalized greeting.
    LatestAiFlow().kickoff(inputs=inputs if inputs else None)


if __name__ == "__main__":
    kickoff()