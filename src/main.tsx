import '@fontsource/libre-caslon-display/latin-400.css';
import '@fontsource/libre-caslon-text/latin-400.css';
import '@fontsource-variable/libre-franklin/wght.css';
import './styles.css';
import { createRoot } from 'react-dom/client';
import { App } from './App';
import { exposeDebug } from './debug';
import { arrive } from './state/link';
import { countVisit } from './visits';

exposeDebug();
arrive();
createRoot(document.getElementById('root')!).render(<App />);
countVisit();
