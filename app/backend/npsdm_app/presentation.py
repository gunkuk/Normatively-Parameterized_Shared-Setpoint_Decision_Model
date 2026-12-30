import numpy as np
from .science import utility, metrics


def fixed_question(bank):
    group = bank.lookup["N5/R041"]
    indices = [int(np.argmin(abs(bank.temperatures - t))) for t in [22.0, 23.0]]
    if indices[0] == indices[1]:
        indices = [0, len(bank.temperatures) - 1]
    a, b = sorted(indices)
    return dict(
        id=f'{group["id"]}:{a}:{b}',
        group_id=group["id"],
        grid=group["grid"],
        a=a,
        b=b,
        source_version=bank.version,
        selection_method="fixed_intro_v2",
        exact_discrete_global=False,
        eig_bits=None,
    )


def present(bank, question, seed, trial_count):
    q = dict(question)
    g = bank.lookup[q["group_id"]]
    t = bank.temperatures[[q["a"], q["b"]]]
    u = utility(t, g["desired"], bank.settings)
    differences = np.abs(t[:, None] - np.array(g["desired"])[None, :])
    q.update(
        presentation_version="scenario-distance-demographics-v2",
        desired=g["desired"],
        temperatures=t.tolist(),
        utilities=u.tolist(),
        metrics={k: v.tolist() for k, v in metrics(u).items()},
        temperature_difference=dict(
            mean_c=differences.mean(axis=1).tolist(),
            worst_c=differences.max(axis=1).tolist(),
            individual_c=differences.tolist(),
        ),
        participants=[
            dict(label=f"Participant {i+1}", **bank.people[person])
            for i, person in enumerate(g["members"])
        ],
        scenario=dict(
            n=g["n"],
            desired_min_c=min(g["desired"]),
            desired_max_c=max(g["desired"]),
            description=f'This scenario combines study records for {g["n"]} people sharing a room. Choose one temperature for the group.',
            provenance="The study provided age and sex. Preferred temperatures are representative values derived from the study. This group is synthetic.",
        ),
        display_seed=seed + trial_count,
        display_order=np.random.default_rng(seed + trial_count).permutation(2).tolist(),
        label="Which shared setpoint would you choose?",
        utility_interpretation="Utility is a model estimate. It does not measure actual comfort.",
    )
    return q
