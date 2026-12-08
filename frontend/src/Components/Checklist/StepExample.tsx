// Third Party
import { ImageIcon } from "lucide-react";
import { Button, Figure } from "react-bootstrap";
import { useTranslation } from "react-i18next";

// AA Onboarding
// Inlined as data URLs, so they work from the Django static folder without a base path
import charlinkImage from "@/assets/charlink-example.png?inline";
import charlinkSelectImage from "@/assets/charlink-select-example.png?inline";
import gsfAuthImage from "@/assets/gsf-auth-example.png?inline";
import sigmaAuditImage from "@/assets/sigma-audit-example.png?inline";

interface ExampleImage {
  src: string;
  alt: string;
}

interface Example {
  images: ExampleImage[];
  caption: string;
}

/** Example images of the steps that have one, by step. */
const useExample = (step: string): Example | null => {
  const { t } = useTranslation();
  if (step === "characters_registered") {
    return {
      images: [
        { src: charlinkImage, alt: t("Example of the CharLink page") },
        { src: charlinkSelectImage, alt: t("Example of the character selection of the EVE login") },
      ],
      caption: t('Open CharLink, press "Login" and select the character. Repeat this for every character.'),
    };
  }
  if (step === "sigma_charlink") {
    return {
      images: [
        { src: charlinkImage, alt: t("Example of the CharLink page of the SIGMA Auth") },
        { src: charlinkSelectImage, alt: t("Example of the character selection of the EVE login") },
        { src: sigmaAuditImage, alt: t("Example screenshot of the Character Audit of the SIGMA Auth") },
      ],
      caption: t(
        'Open CharLink on the SIGMA Auth, press "Login" and select the character. Repeat this for every character. Then scan a screenshot of the Character Audit: it must show "Sigma Grindset" at the top and every character with a green border.',
      ),
    };
  }
  if (step === "goonfleet") {
    return {
      images: [{ src: gsfAuthImage, alt: t("Example screenshot of the characters page of the GSF Auth") }],
      caption: t(
        'The screenshot must show "GSF Auth" at the top and every character with the status "OK" below its name.',
      ),
    };
  }
  return null;
};

export interface StepExampleButtonProps {
  step: string;
  shown: boolean;
  onToggle: () => void;
}

/** Button next to the name of a step that shows or hides its example. */
export const StepExampleButton = ({ step, shown, onToggle }: StepExampleButtonProps) => {
  const { t } = useTranslation();
  return (
    <Button
      size="sm"
      variant="secondary"
      aria-expanded={shown}
      aria-controls={`example-${step}`}
      onClick={onToggle}
    >
      <ImageIcon size={14} className="me-1" />
      {shown ? t("Hide example") : t("Show example")}
    </Button>
  );
};

/** The example images of a step with their caption. */
export const StepExample = ({ step }: { step: string }) => {
  const example = useExample(step);
  if (!example) return null;
  return (
    <Figure id={`example-${step}`} className="mt-2 mb-0 d-block">
      <div className="d-flex flex-wrap align-items-start gap-2 mb-1">
        {example.images.map((image) => (
          <Figure.Image
            key={image.src}
            src={image.src}
            alt={image.alt}
            className="border rounded mb-0"
            fluid
            style={{ maxWidth: 600 }}
          />
        ))}
      </div>
      <Figure.Caption>{example.caption}</Figure.Caption>
    </Figure>
  );
};
