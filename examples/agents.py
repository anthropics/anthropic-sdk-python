#!/usr/bin/env -S uv run python

import os

from anthropic import Anthropic


def main() -> None:
    anthropic = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

    # Create an environment
    environment = anthropic.beta.environments.create(
        name="simple-example-environment",
    )
    print("Created environment:", environment.id)

    # Create an agent
    agent = anthropic.beta.agents.create(
        name="simple-example-agent",
        model="claude-sonnet-5-6",
    )
    print("Created agent:", agent.id)

    # Create a session
    session = anthropic.beta.sessions.create(
        environment_id=environment.id,
        agent={"type": "agent", "id": agent.id, "version": agent.version},
    )
    print("Created session:", session.id)

    # Open the stream first: it only delivers events emitted after it opens.
    print("Streaming events:")
    with anthropic.beta.sessions.events.stream(session.id) as stream:
        anthropic.beta.sessions.events.send(
            session.id,
            events=[
                {
                    "type": "user.message",
                    "content": [{"type": "text", "text": "Hello Claude!"}],
                }
            ],
        )
        for event in stream:
            print(event.to_json(indent=2))
            if event.type == "session.status_idle":
                break


if __name__ == "__main__":
    main()
