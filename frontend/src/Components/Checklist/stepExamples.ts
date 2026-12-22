/** Steps with an example (video, images, explanation) next to their name. */
const EXAMPLE_STEPS = new Set(["characters_registered", "discord", "sigma_charlink", "sigma_mumble", "goonfleet"]);

export const hasStepExample = (step: string) => EXAMPLE_STEPS.has(step);
