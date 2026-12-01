import type { ReactNode } from 'react';

import { CalibrationDoc } from './content/calibration';
import { HardwareDoc } from './content/hardware';
import { IntroductionDoc } from './content/introduction';
import { MarkersDoc } from './content/markers';
import { QuickStartDoc } from './content/quick-start';
import { TroubleshootingDoc } from './content/troubleshooting';
import { WebBridgeDoc } from './content/web-bridge';

const PAGE_RENDERERS: Record<string, () => ReactNode> = {
  '/docs': () => <IntroductionDoc />,
  '/docs/quick-start': () => <QuickStartDoc />,
  '/docs/hardware': () => <HardwareDoc />,
  '/docs/markers': () => <MarkersDoc />,
  '/docs/calibration': () => <CalibrationDoc />,
  '/docs/web-bridge': () => <WebBridgeDoc />,
  '/docs/troubleshooting': () => <TroubleshootingDoc />,
};

export function renderDocPage(url: string): ReactNode | null {
  const render = PAGE_RENDERERS[url];
  return render ? render() : null;
}
