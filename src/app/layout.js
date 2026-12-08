import { Inter } from 'next/font/google';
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

const inter = Inter({
  subsets: ['latin'],
  weight: ['400', '500', '600', '700'],
  display: 'swap',
  variable: '--font-inter',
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
    <html lang="en" className={inter.variable} suppressHydrationWarning>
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
