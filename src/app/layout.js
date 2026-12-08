import localFont from 'next/font/local';
import '../styles/variables.css';
import '../styles/base.css';
import '../styles/reader.css';
import '../styles/graph.css';
import '../styles/wall.css';
import '../styles/assembly3d.css';
import '../styles/revitType.css';
import '../styles/editor.css';
import '../styles/space3d.css';
import '../styles/naming.css';
import '../styles/brain.css';
import '../styles/feed.css';
import '../styles/directory.css';
import '../styles/polish.css';

const interLatin = localFont({
  src: './fonts/inter-latin.woff2',
  weight: '100 900',
  style: 'normal',
  display: 'swap',
  preload: true,
  variable: '--font-inter',
  declarations: [
    {
      prop: 'unicode-range',
      value:
        'U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD',
    },
  ],
});

const interCyrillic = localFont({
  src: './fonts/inter-cyrillic.woff2',
  weight: '100 900',
  style: 'normal',
  display: 'swap',
  preload: false,
  variable: '--font-inter-cyr',
  declarations: [
    {
      prop: 'unicode-range',
      value: 'U+0301, U+0400-045F, U+0490-0491, U+04B0-04B1, U+2116',
    },
  ],
});

export const metadata = {
  title: 'Datum',
  description: 'Datum — Centralized BIM standards, engineering SOPs, task tracker, and editorial knowledge space.',
  robots: {
    index: false,
    follow: false,
  },
};

export const viewport = {
  width: 'device-width',
  initialScale: 1,
  viewportFit: 'cover',
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className={`${interLatin.variable} ${interCyrillic.variable}`} suppressHydrationWarning>
      <head>
        <script
          id="datum-theme-init"
          dangerouslySetInnerHTML={{
            __html:
              "(function(){try{var r=localStorage.getItem('kb2-theme');var t=r?JSON.parse(r):null;document.documentElement.dataset.theme=(t==='dark'||t==='light')?t:(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');}catch(e){}})();",
          }}
        />
      </head>
      <body suppressHydrationWarning>{children}</body>
    </html>
  );
}
