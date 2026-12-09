# Color & Learn — DESIGN.md

Inspired by [VoltAgent/awesome-design-md](https://github.com/VoltAgent/awesome-design-md), this document defines the unified design system for **Color & Learn** (Kids Learning App & Admin Dashboard).

## 1. Visual Direction
- **Kids App (`/`)**: Playful, tactile, high-contrast "Sticker & Toy" aesthetic (inspired by Duolingo + Toca Boca). Soft pastel ambient canvas, crisp white 3px borders, tactile 3D bottom-lip shadows (`0 10px 0 <shade>`), and rounded `Fredoka` + `Nunito` typography.
- **Admin Dashboard (`/admin`)**: Clean, high-clarity SaaS workspace (inspired by Linear + Vercel). Neutral `#f1f5f9` canvas, `#ffffff` elevated cards with `1px solid #e2e8f0` borders, `#4f46e5` primary accent, and `Inter` typography.

## 2. Color Tokens
| Token | Hex | Usage |
| :--- | :--- | :--- |
| `--bg-kids` | `#f8fafc` | Kids app ambient background |
| `--bg-admin` | `#f1f5f9` | Admin dashboard canvas |
| `--surface` | `#ffffff` | Cards, popovers, floating bars |
| `--ink-primary` | `#0f172a` | Headings & primary text |
| `--ink-secondary` | `#475569` | Subtitles, IPA, labels |
| `--accent-indigo` | `#4f46e5` | Admin primary actions |
| `--accent-coral` | `#eb4d4b` | Vocabulary word highlight |
| `--accent-amber` | `#f59e0b` | Stars & completion rewards |

## 3. Typography
- **Kids Display**: `'Fredoka', sans-serif` (700) — sticker titles, category letters, vocabulary words.
- **Kids Body**: `'Nunito', sans-serif` (600–800) — subtitles, IPA, buttons.
- **Admin UI**: `'Inter', sans-serif` (400–800) — tables, forms, charts, navigation.

## 4. Spacing & Radius
- **Base grid**: `8px`
- **Kids Cards**: `border-radius: 28px–32px`, `border: 3px solid #ffffff`
- **Floating Bars**: `border-radius: 24px` or `999px` (pill), `backdrop-filter: blur(10px)`
- **Admin Cards**: `border-radius: 16px`, `padding: 20px–24px`

## 5. Motion & Tactile Physics
- **Hover**: `translateY(-8px) scale(1.03)` with `cubic-bezier(0.34, 1.56, 0.64, 1)`
- **Active/Press**: `translateY(-2px) scale(0.98)`
- **Drawing Focus Mode**: Dim surrounding toolbars (`opacity: 0.45`, `pointer-events: none`) while actively drawing on tablet/touch.
