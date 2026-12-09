/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./build_static.py"],
  theme: {
    extend: {
      colors: {
        paper: '#FAF9F5',
        stonewarm: '#F2EFE9',
        obsidian: '#141413',
        ivory: '#F7F5F0',
        champagne: '#C8A97E',
        ink: '#1C1B19',
        taupe: '#6E6A63',
        sage: '#2B5943',
        sagetint: '#EBF3EE',
        amberwarm: '#9A6B2F',
        ambertint: '#FBF3E8',
      },
      fontFamily: {
        serif: ['"Noto Serif SC"', 'Georgia', 'serif'],
        sans: ['"Inter"', '-apple-system', 'BlinkMacSystemFont', '"PingFang SC"', '"Microsoft YaHei"', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      }
    }
  },
  plugins: [],
}
