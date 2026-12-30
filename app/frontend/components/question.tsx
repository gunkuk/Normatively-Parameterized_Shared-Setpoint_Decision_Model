"use client";
import { useState } from "react";
import { FigureFrame } from "./figure";
import { Button } from "./ui/button";
type Question = Record<string, any>;
export function QuestionPanel({
  question: q,
  busy,
  onAnswer,
}: {
  question: Question;
  busy: boolean;
  onAnswer: (value: number | string) => void;
}) {
  const [expanded, setExpanded] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const n = q.scenario.n;
  return (
    <FigureFrame title="Question">
      <section className="question-panel" aria-label="Shared setpoint question">
        <header className="card scenario">
          <span className="eyebrow">Simulated scenario · {n} occupants · One room</span>
          <h2>Choose a shared setpoint for {n} occupants</h2>
          <p>{q.scenario.description}</p>
          <p>
            Preferred temperatures range from{" "}
            <strong>
              {q.scenario.desired_min_c.toFixed(1)}–
              {q.scenario.desired_max_c.toFixed(1)}°C
            </strong>
            . All occupants share one setpoint.
          </p>
          <p className="muted">{q.scenario.provenance}</p>
        </header>
        <h2>Which setpoint would you choose?</h2>
        <p className="muted">
          Each deviation is the absolute difference between the preferred temperature
          and the shared setpoint. Smaller deviations mean a closer match.
        </p>
        <div className="grid">
          {q.display_order.map((index: number, position: number) => (
            <article className="card choice" key={index}>
              <span className="eyebrow">
                {position === 0 ? "Option A" : "Option B"}
              </span>
              <div className="temperature">
                {q.temperatures[index].toFixed(1)}
                <small>°C</small>
              </div>
              <div className="difference">
                <span>Average deviation for {n} occupants</span>
                <strong>
                  {q.temperature_difference.mean_c[index].toFixed(2)}°C
                </strong>
              </div>
              <div className="difference">
                <span>Maximum deviation</span>
                <strong>
                  {q.temperature_difference.worst_c[index].toFixed(2)}°C
                </strong>
              </div>
              <Button disabled={busy} onClick={() => onAnswer(index)}>
                Choose {q.temperatures[index].toFixed(1)}°C
              </Button>
            </article>
          ))}
        </div>
        <details
          className="card"
          onToggle={(e) => setExpanded(e.currentTarget.open)}
        >
          <summary>Compare individual utilities anonymously</summary>
          {expanded && (
            <>
              <h3>How does each option affect each occupant?</h3>
              <p className="muted">
                Each bar converts the temperature deviation into a modeled utility from 0 to 1.
                A value of 1 means the setpoint matches the preferred temperature. These scores
                are model estimates. Select a participant to see the study inputs.
              </p>
              <div className="utility-legend">
                {q.display_order.map((ix: number, pos: number) => (
                  <span key={ix}>
                    <i className={pos === 0 ? "left-key" : "right-key"} />
                    {pos === 0 ? "A" : "B"} · {q.temperatures[ix].toFixed(1)}°C
                  </span>
                ))}
              </div>
              <div className="utility-axis" aria-hidden="true">
                <span>Modeled utility</span>
                <span>0</span>
                <span>0.5</span>
                <span>1</span>
              </div>
              <div
                className="utility-chart"
                aria-label="Modeled utility by participant for the two options"
              >
                {q.participants.map((person: Question, i: number) => (
                  <button
                    key={i}
                    className={`person-row ${selected === i ? "selected" : ""}`}
                    aria-label={`${person.label} details`}
                    aria-expanded={selected === i}
                    aria-controls="person-detail"
                    onClick={() => setSelected(selected === i ? null : i)}
                  >
                    <span>{person.label}</span>
                    <span className="paired-bars">
                      {q.display_order.map((ix: number, pos: number) => (
                        <span className="utility-track" key={ix}>
                          <span
                            className={pos === 0 ? "left-fill" : "right-fill"}
                            style={{ width: `${q.utilities[ix][i] * 100}%` }}
                          />
                          <b>{q.utilities[ix][i].toFixed(3)}</b>
                        </span>
                      ))}
                    </span>
                    <span aria-hidden="true">Details ›</span>
                  </button>
                ))}
              </div>
              <p className="muted">
                Utility scale: 0 to 1. Longer bars indicate a closer temperature match.
              </p>
              {selected !== null && (
                <aside
                  id="person-detail"
                  className="person-detail"
                  aria-live="polite"
                >
                  <h3>{q.participants[selected].label}</h3>
                  <dl>
                    <div>
                      <dt>Sex</dt>
                      <dd>{q.participants[selected].sex}</dd>
                    </div>
                    <div>
                      <dt>Age at the time of the study</dt>
                      <dd>{q.participants[selected].age} years</dd>
                    </div>
                    <div>
                      <dt>Preferred temperature</dt>
                      <dd>{q.participants[selected].desired_c.toFixed(1)}°C</dd>
                    </div>
                  </dl>
                  <p className="muted">
                    The preferred temperature is a representative value derived from the study.
                    Age and sex are shown for context. They do not affect question selection or utility.
                  </p>
                </aside>
              )}
              <div className="equality-panel">
                <h3>How evenly is utility distributed?</h3>
                <p>
                  Equality is 1 minus the Gini coefficient. The closer it is to 1,
                  the more similar the utilities. Equality can be high even when
                  everyone has low utility.
                </p>
                <div className="grid">
                  {q.display_order.map((ix: number) => (
                    <p key={ix}>
                      Equality at {q.temperatures[ix].toFixed(1)}°C{" "}
                      <strong>{q.metrics.equality[ix].toFixed(3)}</strong>
                    </p>
                  ))}
                </div>
              </div>
            </>
          )}
        </details>
        <Button
          variant="outline"
          disabled={busy}
          onClick={() => onAnswer("skip")}
        >
          Skip this question without recording a preference
        </Button>
      </section>
    </FigureFrame>
  );
}
