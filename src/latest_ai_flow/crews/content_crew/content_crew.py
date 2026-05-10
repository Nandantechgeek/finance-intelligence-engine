from typing import List

from crewai import Agent, Crew, Process, Task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.project import CrewBase, agent, crew, task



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
            tools=[],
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
        )

    @task
    def news_task(self) -> Task:
        return Task(
            config=self.tasks_config["news_task"],
        )

    @task
    def risk_task(self) -> Task:
        return Task(
            config=self.tasks_config["risk_task"],
        )

    @task
    def notification_task(self) -> Task:
        return Task(
            config=self.tasks_config["notification_task"],
        )

    @crew
    def crew(self) -> Crew:
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )