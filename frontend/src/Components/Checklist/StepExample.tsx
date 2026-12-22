// React
import { useState } from "react";

// Third Party
import { ImageIcon } from "lucide-react";
import { Button, ButtonGroup, Figure } from "react-bootstrap";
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

/** Example images and explanation of the steps that have one, by step. */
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
  if (step === "discord") {
    return {
      // The video shows everything, there are no pictures
      images: [],
      caption: t(
        'Open "Services", press the yellow button with the check mark at Discord and log in at Discord. Then press "Authorize": you are back at "Services" and Discord is activated. A Discord account can only be linked to one account of this auth.',
      ),
    };
  }
  if (step === "sigma_charlink") {
    return {
      images: [
        { src: charlinkSelectImage, alt: t("Example of the character selection of the EVE login") },
        { src: sigmaAuditImage, alt: t("Example screenshot of the Character Audit of the SIGMA Auth") },
      ],
      caption: t(
        'On the SIGMA Auth open "Character/Corp Audits" > "Character Audit", press "Add Character" at the top right and select the character. Repeat this for every character. Then open the "Account List" and take the screenshot there: it must show "Sigma Grindset" at the top and every character with a green border.',
      ),
    };
  }
  if (step === "sigma_mumble") {
    return {
      // The video shows everything, there are no pictures
      images: [],
      caption: t(
        'Install Mumble. On the SIGMA Auth open "Services", activate Mumble and copy the password. Then press the green arrow and enter the password in Mumble: you are connected when you see the channels. Finally set your push-to-talk keys.',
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

export interface StepExampleProps {
  step: string;
  /** Video of the step, set in the Django admin. */
  videoUrl?: string | null;
  /** The step has a screenshot scan: explain how the member checks it. */
  scan?: boolean;
}

/** The example of a step: the video or the images, with the caption and the screenshot check.
 * With both, the video comes first and the member can switch to the images. */
export const StepExample = ({ step, videoUrl, scan = false }: StepExampleProps) => {
  const { t } = useTranslation();
  const example = useExample(step);
  const [showImages, setShowImages] = useState(false);
  if (!example) return null;
  const canSwitch = Boolean(videoUrl) && example.images.length > 0;
  return (
    <Figure id={`example-${step}`} className="mt-2 mb-0 d-block">
      {canSwitch && (
        <ButtonGroup size="sm" className="mb-2" aria-label={t("Video or pictures")}>
          <Button
            variant={showImages ? "secondary" : "primary"}
            aria-pressed={!showImages}
            onClick={() => setShowImages(false)}
          >
            {t("Video")}
          </Button>
          <Button
            variant={showImages ? "primary" : "secondary"}
            aria-pressed={showImages}
            onClick={() => setShowImages(true)}
          >
            {t("Pictures")}
          </Button>
        </ButtonGroup>
      )}
      {videoUrl && !showImages ? (
        // The videos have no sound and explain the steps as text in the picture
        <video
          src={videoUrl}
          aria-label={t("Video of the step")}
          className="border rounded d-block w-100 mb-2"
          style={{ maxWidth: 600 }}
          controls
          muted
          playsInline
          preload="metadata"
        />
      ) : (
        <div className="d-flex flex-wrap align-items-start gap-2 mb-1">
          {example.images.map((image) => (
            <Figure.Image
              key={image.src}
              src={image.src}
              alt={image.alt}
              className="border rounded mb-0"
              // Not `fluid`: a fixed max-width would let the image run out of a phone
              style={{ maxWidth: "min(100%, 600px)", height: "auto" }}
            />
          ))}
        </div>
      )}
      <Figure.Caption>
        {example.caption}
        {scan && (
          <span className="d-block mt-1">
            {t(
              'Check it yourself: take a screenshot of the page and paste it here with Ctrl+V, or choose the file with "Scan screenshot". Your browser reads the picture, it is not uploaded. Every character found is ticked, then a mentor confirms it.',
            )}
          </span>
        )}
      </Figure.Caption>
    </Figure>
  );
};
