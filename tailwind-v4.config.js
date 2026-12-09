/** @type {import('tailwindcss').Config} */
/* v4 模板(Gemini Canvas 定稿 template_v2.html)专用:与模板内联 tailwind.config 同款主题 */
module.exports = {
  content: ["./template_v2.html", "./build_static.py"],
  theme: {
    extend: {
      colors: {
        paper: '#FAF9F5',
        card: '#FFFFFF',
        line: '#E7E5DF',
        obsidian: '#141413',
        champagne: '#C8A26A',
        emeraldbrand: '#059669',
        ink: '#1C1B19',
        muted: '#6E6A63',
      },
      fontFamily: {
        serif: ['"Noto Serif SC"', '"Songti SC"', 'Georgia', 'serif'],
        sans: ['"Inter"', '-apple-system', 'BlinkMacSystemFont', '"PingFang SC"', '"Microsoft YaHei"', 'sans-serif'],
      }
    }
  },
  plugins: [],
}
