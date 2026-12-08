/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cream: {
          DEFAULT: '#F5F2E8',
          light: '#FAF8F2',
          card: '#FFFFFF',
          dark: '#EAE5D5'
        },
        gluco: {
          black: '#0F0F11',
          lime: '#C8F828',
          'lime-light': '#E2FF70',
          blue: '#2B59FF',
          'blue-light': '#D9E8F5',
          'blue-soft': '#A6C8FF',
          pink: '#FF6B8B',
          'pink-light': '#FFE2E8',
          yellow: '#FFE885',
          gray: '#E3DFD4',
          'gray-dark': '#6B685E'
        }
      },
      fontFamily: {
        display: ['"Bebas Neue"', 'Anton', 'Oswald', 'sans-serif'],
        body: ['Inter', '"DM Sans"', 'sans-serif'],
      },
      borderWidth: {
        '3': '2.5px',
      },
      boxShadow: {
        'brutal': '2px 2px 0px 0px #0F0F11',
        'brutal-lg': '3px 3px 0px 0px #0F0F11',
        'brutal-sm': '1px 1px 0px 0px #0F0F11',
      },
      borderRadius: {
        '3xl': '1.75rem',
        '4xl': '2.25rem',
      }
    },
  },
  plugins: [],
}
