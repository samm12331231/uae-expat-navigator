const apiOrigin = document.querySelector('meta[name="navigator-api"]')?.content;
export const endpoint = path => apiOrigin ? new URL(path, apiOrigin).href : path;
