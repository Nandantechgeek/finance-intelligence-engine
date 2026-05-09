from pydantic import BaseModel

from crewai.flow import Flow, listen, start

from latest_ai_flow.crews.content_crew.content_crew import ResearchCrew


class ResearchFlowState(BaseModel):
    topic: str = ""
    report: str = ""


class LatestAiFlow(Flow[ResearchFlowState]):

    @start()
    def prepare_topic(self):
        # self.state.topic = "AI Agents"
        self.state.topic = "Fast growing non banking finance companies listed in India in 2025 and 2026"
        print(f"Topic: {self.state.topic}")

    @listen(prepare_topic)
    def run_research(self):
        result = ResearchCrew().crew().kickoff(
            inputs={"topic": self.state.topic}
        )
        self.state.report = result.raw
        print("Research crew finished.")

    @listen(run_research)
    def summarize(self):
        print("Report path: output/report.md")


def kickoff():
    LatestAiFlow().kickoff()


if __name__ == "__main__":
    kickoff()