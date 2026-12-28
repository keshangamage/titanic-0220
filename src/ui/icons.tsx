import type { ReactNode, SVGProps } from 'react';

const I = ({ children, ...p }: SVGProps<SVGSVGElement> & { children: ReactNode }) => (
  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="1.6"
    strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false" {...p}>
    {children}
  </svg>
);

export const PlayIcon = () => <I><path d="M8 5.5v13l10.5-6.5z" fill="currentColor" /></I>;
export const PauseIcon = () => <I strokeWidth="2.6"><path d="M8.5 6v12M15.5 6v12" /></I>;
export const RestartIcon = () => <I><path d="M5 5v5h5" /><path d="M5.6 10A7.5 7.5 0 1 1 4.5 14" /></I>;
export const BackIcon = () => <I><path d="M11 7l-5 5 5 5M18 7l-5 5 5 5" /></I>;
export const ForwardIcon = () => <I><path d="M13 7l5 5-5 5M6 7l5 5-5 5" /></I>;
export const PrevIcon = () => <I><path d="M6.5 6v12" /><path d="M17.5 6.5v11L9.5 12z" /></I>;
export const NextIcon = () => <I><path d="M17.5 6v12" /><path d="M6.5 6.5v11l8-5.5z" /></I>;
export const SoundOnIcon = () => <I><path d="M4.5 9.5v5h3.5l4.5 4v-13L8 9.5z" /><path d="M16 9a4.2 4.2 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11" /></I>;
export const SoundOffIcon = () => <I><path d="M4.5 9.5v5h3.5l4.5 4v-13L8 9.5z" /><path d="M16.5 9.8l4.4 4.4M20.9 9.8l-4.4 4.4" /></I>;
export const EyeIcon = () => <I><path d="M2.8 12S6.2 5.8 12 5.8 21.2 12 21.2 12 17.8 18.2 12 18.2 2.8 12 2.8 12z" /><circle cx="12" cy="12" r="2.7" /></I>;
export const LinkIcon = () => <I><path d="M10 14a4 4 0 0 0 5.7 0l3.1-3.1a4 4 0 0 0-5.7-5.7l-1.2 1.2" /><path d="M14 10a4 4 0 0 0-5.7 0l-3.1 3.1a4 4 0 0 0 5.7 5.7l1.2-1.2" /></I>;
export const SettingsIcon = () => <I><path d="M4 7h9M17 7h3M4 17h3M11 17h9M4 12h3M11 12h9" /><circle cx="15" cy="7" r="1.9" /><circle cx="9" cy="17" r="1.9" /><circle cx="9" cy="12" r="1.9" /></I>;
export const FullscreenIcon = () => <I><path d="M4.5 9V4.5H9M15 4.5h4.5V9M19.5 15v4.5H15M9 19.5H4.5V15" /></I>;
export const BookIcon = () => <I><path d="M12 6.5C10 5 7.2 4.6 4 5v13c3.2-.4 6 0 8 1.5 2-1.5 4.8-1.9 8-1.5V5c-3.2-.4-6 0-8 1.5z" /><path d="M12 6.5v13" /></I>;
export const CloseIcon = () => <I><path d="M6 6l12 12M18 6L6 18" /></I>;
export const ListIcon = () => <I><path d="M9 6.5h11M9 12h11M9 17.5h11" /><path d="M4.5 6.5h.01M4.5 12h.01M4.5 17.5h.01" strokeWidth="2.4" /></I>;
export const QuoteIcon = () => <I><path d="M4.5 5.5h15v10.5h-8L7.5 19.5V16h-3z" /><path d="M8.5 9.3h7M8.5 12.2h4.5" /></I>;
export const DoorIcon = () => <I><path d="M7 20.5V4h10v16.5M4.5 20.5h15" /><path d="M13.8 12.3h.01" strokeWidth="2.4" /></I>;
export const WalkIcon = () => <I><circle cx="12.6" cy="4.6" r="1.6" /><path d="M12.4 8.6 10.6 14l3 2.4.8 4.6M10.6 14l-1.4 3.2L6.6 21M12.4 8.6 9 10.4l-1 3M12.4 8.6l2.4 3 3 1" /></I>;
export const CameraIcon = () => <I><path d="M4 8.5h3.5L9 6h6l1.5 2.5H20v10H4z" /><circle cx="12" cy="13" r="3.2" /></I>;
export const PhotoIcon = () => <I><path d="M4 8.5V5h3.5M16.5 5H20v3.5M20 15.5V19h-3.5M7.5 19H4v-3.5" /><circle cx="12" cy="12" r="3.4" /></I>;
export const MapIcon = () => <I><path d="M4 6.5l5-2 6 2 5-2v13l-5 2-6-2-5 2z" /><path d="M9 4.5v13M15 6.5v13" /></I>;
export const SectionIcon = () => <I><path d="M3 9.5h18l-2 7.5H5.5z" /><path d="M8 9.5V17M12 9.5V17M16 9.5V17" /><path d="M7 9.5V6.5h9v3" /></I>;
/** The ship whole, and as she lies: the bow in the mud. */
export const ShipIcon = () => <I><path d="M3 13.5h18l-2 5H6z" /><path d="M7 13.5v-3h10v3M9 10.5V6M12 10.5V6M15 10.5V6" /></I>;
export const WreckIcon = () => <I><path d="M3 19.5h18" /><path d="M4.5 16.5 7 9.8l5.4 1.6 1-1.7 2.3 2.2 3.3 1-1 3.6" /></I>;
export const OutlineIcon = () => <I strokeDasharray="0.1 3.1" strokeWidth="2"><path d="M5 19V8l7-4 7 4v11z" /><path d="M9.5 19v-6h5v6" /></I>;
export const ResetIcon = () => <I><circle cx="12" cy="12" r="7" /><path d="M12 2.5V7M12 17v4.5M2.5 12H7M17 12h4.5" /></I>;
export const ZoomTimeIcon = () => <I><path d="M4 12h16M7 8l-3 4 3 4M17 8l3 4-3 4" /></I>;
