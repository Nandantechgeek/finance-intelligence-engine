from typing import List

from pydantic import BaseModel

from crewai import Agent, Crew, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.project import CrewBase, agent, crew, task

from latest_ai_flow.tools.finance_tool import YFinanceTool


class ResearchOutput(BaseModel):
    company: str
    research_summary: str
    summary: str
    risks: str
    opportunities: str
    sentiment: str
    confidence_score: float


class NewsOutput(BaseModel):
    news_analysis: str
    sentiment: str
    summary: str
    confidence_score: float


class RiskOutput(BaseModel):
    risk_analysis: str
    summary: str
    risks: str
    confidence_score: float


class NotificationOutput(BaseModel):
    final_recommendation: str
    summary: str
    sentiment: str
    confidence_score: float


@CrewBase
class ResearchCrew:

    agents: List[BaseAgent]
    tasks: List[Task]

    agents_config = "config/agents.yaml"
    tasks_config = "config/tasks.yaml"

    @agent
    def researcher(self) -> Agent:
        return Agent(
            config=self.agents_config["researcher"],
            verbose=True,
            tools=[YFinanceTool()],
        )

    @agent
    def news_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["news_analyst"],
            verbose=True,
            tools=[],
        )

    @agent
    def risk_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config["risk_analyst"],
            verbose=True,
        )

    @agent
    def notification_agent(self) -> Agent:
        return Agent(
            config=self.agents_config["notification_agent"],
            verbose=True,
        )

    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config["research_task"],
            output_pydantic=ResearchOutput,
        )

    @task
    def news_task(self) -> Task:
        return Task(
            config=self.tasks_config["news_task"],
            output_pydantic=NewsOutput,
            context=[self.research_task()],
        )

    @task
    def risk_task(self) -> Task:
        return Task(
            config=self.tasks_config["risk_task"],
            output_pydantic=RiskOutput,
            context=[self.news_task()],
        )

    @task
    def notification_task(self) -> Task:
        return Task(
            config=self.tasks_config["notification_task"],
            output_pydantic=NotificationOutput,
            context=[self.risk_task()],
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )