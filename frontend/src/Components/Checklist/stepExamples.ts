/** Steps with example images next to their name. */
const EXAMPLE_STEPS = new Set(["sigma_charlink", "goonfleet"]);

export const hasStepExample = (step: string) => EXAMPLE_STEPS.has(step);
