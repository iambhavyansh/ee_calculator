import { createBrowserRouter, Link } from "react-router-dom";
import App from "@/App";
import { CatalogPage } from "@/features/catalog/CatalogPage";
import { NyquistPage } from "@/features/control/nyquist/NyquistPage";
import { BodePage } from "@/features/control/bode/BodePage";
import { PoleZeroPage } from "@/features/control/pole_zero/PoleZeroPage";
import { RouthHurwitzPage } from "@/features/control/routh_hurwitz/RouthHurwitzPage";
import { RootLocusPage } from "@/features/control/root_locus/RootLocusPage";
import { StateSpaceToTfPage } from "@/features/control/state_space_to_transfer_function/StateSpaceToTfPage";
import { TimeDomainPage } from "@/features/control/time_domain/TimeDomainPage";
import { ConvolutionPage } from "@/features/signals/convolution/ConvolutionPage";
import { FourierSeriesPage } from "@/features/signals/fourier_series/FourierSeriesPage";
import { LaplacePage } from "@/features/signals/laplace/LaplacePage";
import { ZTransformPage } from "@/features/signals/z_transform/ZTransformPage";
import { SamplingPage } from "@/features/signals/sampling/SamplingPage";
import { WaveformPage } from "@/features/signals/waveform/WaveformPage";
import { DifferentialEquationPage } from "@/features/signals/differential_equation/DifferentialEquationPage";
import { TheveninPage } from "@/features/circuits/thevenin/TheveninPage";
import { Button } from "@/components/ui/button";

export const router = createBrowserRouter([
  {
    path: "/",
    element: <App />,
    children: [
      {
        index: true,
        element: <CatalogPage />,
      },
      {
        path: "calculators",
        element: <CatalogPage />,
      },
      {
        path: "control/nyquist",
        element: <NyquistPage />,
      },
      {
        path: "control/bode",
        element: <BodePage />,
      },
      {
        path: "control/pole-zero",
        element: <PoleZeroPage />,
      },
      {
        path: "control/routh-hurwitz",
        element: <RouthHurwitzPage />,
      },
      {
        path: "control/root-locus",
        element: <RootLocusPage />,
      },
      {
        path: "control/state-space-to-transfer-function",
        element: <StateSpaceToTfPage />,
      },
      {
        path: "control/time-domain",
        element: <TimeDomainPage />,
      },
      {
        path: "signals/convolution",
        element: <ConvolutionPage />,
      },
      {
        path: "signals/fourier-series",
        element: <FourierSeriesPage />,
      },
      {
        path: "signals/laplace",
        element: <LaplacePage />,
      },
      {
        path: "signals/z-transform",
        element: <ZTransformPage />,
      },
      {
        path: "signals/sampling",
        element: <SamplingPage />,
      },
      {
        path: "signals/waveform",
        element: <WaveformPage />,
      },
      {
        path: "signals/differential-equation",
        element: <DifferentialEquationPage />,
      },
      {
        path: "circuits/thevenin",
        element: <TheveninPage />,
      },
      {
        path: "*",
        element: (
          <div className="container max-w-md py-16 text-center space-y-4">
            <h2 className="text-xl font-bold">Page Not Found</h2>
            <p className="text-sm text-muted-foreground">
              The requested calculator or page does not exist.
            </p>
            <Link to="/">
              <Button size="sm">Back to Home</Button>
            </Link>
          </div>
        ),
      },
    ],
  },
]);
