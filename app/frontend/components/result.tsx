"use client";
import { FigureFrame } from "./figure";
type Data = Record<string, any>;
const number = (value: number | null) =>
  value === null ? "∞" : Number(value).toFixed(2);
const intervals = (data: Data) =>
  (data.credible_set ?? [])
    .map(([a, b]: [number, number | null]) => `[${number(a)}, ${number(b)}]`)
    .join(" ∪ ");

export function PosteriorChart({ data }: { data: Data }) {
  const weights: number[] = data.weights ?? [];
  const maximum = Math.max(...weights, 0.001);
  const x = (q: number) => 76 + q * 820;
  const y = (p: number) => 250 - (p / maximum) * 180;
  const identified = data.status !== "UNIDENTIFIED";
  const selected = (node: number) =>
    data.credible_set?.some(
      ([lo, hi]: [number, number | null]) =>
        node >= lo && (hi === null || node <= hi),
    );
  return (
    <div className="posterior-plot">
      <svg
        viewBox="0 0 960 350"
        role="img"
        aria-label="Probability mass and credible set for ε on the transformed axis q=ε/(1+ε)."
      >
        <text x="76" y="27" fontSize="18">
          {identified ? "Posterior mass" : "Prior mass"} per grid cell (%)
        </text>
        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <line
              x1="76"
              x2="896"
              y1={y(f * maximum)}
              y2={y(f * maximum)}
              stroke="#d7e0e2"
            />
            <text x="63" y={y(f * maximum) + 6} textAnchor="end" fontSize="17">
              {(100 * f * maximum).toFixed(1)}
            </text>
          </g>
        ))}
        {weights.map((w, i) => (
          <rect
            key={i}
            x={x(i / weights.length) + 1}
            y={y(w)}
            width={Math.max(1, 820 / weights.length - 2)}
            height={250 - y(w)}
            fill={identified && selected(data.nodes[i]) ? "#086b62" : "#a1aeb5"}
          >
            <title>
              ε {number(data.nodes[i])}: {(100 * w).toFixed(3)}%
            </title>
          </rect>
        ))}
        {identified && (
          <line
            x1={x(data.median / (1 + data.median))}
            x2={x(data.median / (1 + data.median))}
            y1="57"
            y2="250"
            stroke="#172b37"
            strokeDasharray="5 4"
            strokeWidth="2"
          />
        )}
        {[0, 0.25, 0.5, 0.75, 1].map((q, i) => (
          <g key={q}>
            <line x1={x(q)} x2={x(q)} y1="250" y2="257" stroke="#172b37" />
            <text x={x(q)} y="279" textAnchor="middle" fontSize="19">
              {["0", "⅓", "1", "3", "∞"][i]}
            </text>
          </g>
        ))}
        <text x="486" y="309" textAnchor="middle" fontSize="18">
          Inequality aversion ε on the transformed axis q = ε / (1 + ε)
        </text>
        <text x="76" y="340" fontSize="16">
          Low ε prioritizes mean utility
        </text>
        <text x="896" y="340" textAnchor="end" fontSize="16">
          High ε gives more weight to low utility
        </text>
      </svg>
      <p className="plot-legend">
        {identified
          ? "Green: credible set · Gray: other cells · Dashed line: posterior median"
          : "Gray: prior distribution before any responses. No preference estimate yet."}
      </p>
    </div>
  );
}

export function ResultFigure({
  result,
  count,
}: {
  result: Data;
  count: number;
}) {
  const data = result.common;
  const identified = data.status !== "UNIDENTIFIED";
  const contextual = result.stage === "CONTEXTUAL";
  return (
    <FigureFrame title="Results">
      <header className="figure-heading">
        <span className="eyebrow">
          Preference estimate · {count} valid {count === 1 ? "response" : "responses"} ·{" "}
          {contextual ? "Context-specific" : "Common parameter"}
        </span>
        <h2>
          {contextual
            ? "How your priorities vary by context"
            : "How you choose a shared setpoint"}
        </h2>
        <p>
          Your choices reveal how much weight you give to mean utility
          and to the occupants with the lowest utility.
        </p>
      </header>
      <div className="result-stat-grid">
        <div>
          <span>
            {contextual
              ? "Common benchmark · Posterior median"
              : "Common ε · Posterior median"}
          </span>
          <strong>{identified ? number(data.median) : "Unidentified"}</strong>
          <small>
            {identified
              ? "Provisional estimate under the current model"
              : "Choose an option to start estimating ε"}
          </small>
        </div>
        <div>
          <span>
            {(100 * data.requested_mass).toFixed(0)}% Bayesian credible set
          </span>
          <strong className="interval-value">
            {identified ? intervals(data) : "Awaiting responses"}
          </strong>
          <small>
            {identified
              ? `Posterior mass covered: ${(100 * data.attained_mass).toFixed(1)}% · ∪ joins disjoint intervals`
              : "The prior median describes the model before any personal choices."}
          </small>
        </div>
      </div>
      <PosteriorChart data={data} />
      {identified && data.warnings?.length > 0 && (
        <p className="result-caution">
          {data.warnings.includes("BOUNDARY_TAIL_UNIDENTIFIED") &&
            "The credible set reaches a boundary, so the tail remains uncertain. "}
          {data.warnings.includes("MULTIMODAL_CREDIBLE_SET") &&
            "The credible set contains multiple intervals."}
        </p>
      )}
      {contextual && (
        <section className="context-summary">
          <h3>Posterior median ε by context</h3>
          <p>
            Each cell combines group size (N) with a preferred-temperature heterogeneity
            band (H). Only identified cells have an estimate.
          </p>
          <div className="heatmap">
            {Object.entries(result.grids).map(([key, value]) => {
              const v = value as Data;
              return (
                <div className="cell" key={key}>
                  <span>{key}</span>
                  <strong>
                    {v.status === "UNIDENTIFIED" ? "Unidentified" : number(v.median)}
                  </strong>
                </div>
              );
            })}
          </div>
          <p>
            Use the common distribution above as a benchmark. Review the context-specific
            policies and the single fixed policy separately.
          </p>
        </section>
      )}
      <footer className="figure-footnote">
        The credible set depends on the prior and response model. It can differ from
        the strict consistency interval. These estimates still need field calibration.
      </footer>
    </FigureFrame>
  );
}
