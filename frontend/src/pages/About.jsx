import { Info, AlertTriangle } from "lucide-react";
import Card from "../components/Card.jsx";
import Chip from "../components/Chip.jsx";
import PageHeader from "../components/PageHeader.jsx";
import "../styles/about/about.css";

const DATASETS = [
  {
    name: "ODIR-5K",
    source: "Li et al., 2021",
    url: "https://doi.org/10.1007/978-3-030-71058-3_11",
  },
  {
    name: "ORIGA",
    source: "Zhang et al., 2010",
    url: "https://doi.org/10.1109/IEMBS.2010.5626137",
  },
  {
    name: "DRISHTI-GS",
    source: "Sivaswamy et al., 2014",
    url: "https://doi.org/10.1109/ISBI.2014.6867807",
  },
  {
    name: "ACRIMA",
    source: "Diaz-Pinto et al., 2019",
    url: "https://doi.org/10.1186/s12938-019-0649-y",
  },
  {
    name: "retina_dataset_2016",
    source: "GitHub repository, 2016",
    url: "https://github.com/yiweichen04/retina_dataset",
  },
];

function About() {
  return (
    <main className="main">
      <PageHeader
        eyebrow={
          <>
            System reference /{" "}
            <span className="about__crumb">Documentation</span>
          </>
        }
        title="About"
      />

      <div className="about__grid">
        <div className="about__column">
          <Card
            className="about__card"
            title="01 / What DUAL is"
            aside={
              <Chip tone="neutral" icon={Info}>
                Triage, not diagnosis
              </Chip>
            }
          >
            <p className="about__text">
              A student research prototype that flags possible cataract and
              glaucoma from one fundus photograph of one eye, so the eye can be
              referred for a full examination. It is triage, not diagnosis. It
              is not a medical device and is not FDA cleared. Non-commercial
              academic project, Pace University CS691, team EyeQ.
            </p>
          </Card>

          <Card className="about__card" title="02 / How it works">
            <p className="about__text">
              One shared ResNet backbone with two heads: cataract vs not, and
              glaucoma vs not. Scores are calibrated on ODIR-5K validation data.
              When the photo is poor or the model is unsure, it answers
              Uncertain, refer.
            </p>
          </Card>

          <Card className="about__card" title="03 / Training and testing">
            <p className="about__text">
              Trained only on ODIR-5K. Tested on photos it never saw: glaucoma
              on ORIGA, DRISHTI-GS and ACRIMA; cataract and glaucoma on
              retina_dataset_2016. Results (AUROC, where 1.0 is perfect and 0.5
              is chance): on held-out ODIR-5K photos, 0.995 for cataract and
              0.921 for glaucoma. On the outside sets it was lower: cataract
              0.909 on retina_dataset_2016; glaucoma 0.869 on DRISHTI-GS, 0.766
              on ORIGA and 0.760 on retina_dataset_2016. On ACRIMA, whose photos
              are tight crops of the optic disc, it was near chance (0.510).
            </p>
          </Card>

          <section className="about__limits">
            <h2 className="about__limits-title label-mono">
              <AlertTriangle size={16} aria-hidden="true" />
              Known limits
            </h2>
            <p className="about__text">
              Cataract testing on outside data relies on a single dataset
              (retina_dataset_2016) whose origin is not documented, so cataract
              results are less certain than glaucoma results. The model may
              confuse a hazy or blurry photo with cataract. Heatmaps show what
              influenced a score, not proof of disease. Calibration may be
              weaker on photos from other cameras.
            </p>
          </section>
        </div>

        <div className="about__column">
          <Card className="about__card" title="04 / Model version">
            <p className="about__version mono-score">v1.0 (demo)</p>
          </Card>

          <Card className="about__card" title="05 / Dataset credits">
            <ul className="about__datasets">
              {DATASETS.map((dataset) => (
                <li key={dataset.name} className="about__dataset">
                  <span className="mono-reference">{dataset.name}</span>
                  <a
                    href={dataset.url}
                    target="_blank"
                    rel="noreferrer"
                    className="about__source caption-rg"
                  >
                    {dataset.source}
                  </a>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      </div>
    </main>
  );
}

export default About;
