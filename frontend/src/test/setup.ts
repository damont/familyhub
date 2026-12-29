import '@testing-library/jest-dom'

// jsdom doesn't implement scrolling.
window.scrollTo = () => {}
