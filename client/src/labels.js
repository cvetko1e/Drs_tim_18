// Vrednosti koje koristi Engine i njihov prikaz korisniku.

export const GENDERS = { muski: 'Muški', zenski: 'Ženski', drugo: 'Drugo' }

export const ROLES = { ribolovac: 'Ribolovac', autor: 'Autor', admin: 'Administrator' }

export const WATER_TYPES = {
  reka: 'Reka',
  jezero: 'Jezero',
  kanal: 'Kanal',
  more: 'More',
  sljuncara: 'Šljunčara',
  drugo: 'Drugo',
}

export const SEASONS = {
  prolece: 'Proleće',
  leto: 'Leto',
  jesen: 'Jesen',
  zima: 'Zima',
  cela_godina: 'Cela godina',
}

export const TIMES_OF_DAY = {
  jutro: 'Jutro',
  dan: 'Dan',
  vece: 'Veče',
  noc: 'Noć',
  ceo_dan: 'Ceo dan',
}

export const DIFFICULTIES = { pocetnik: 'Početnik', srednji: 'Srednji', napredni: 'Napredni' }

export const TAGS = {
  night_fishing: 'Noćni ribolov',
  free_access: 'Besplatno',
  kid_friendly: 'Pogodno za decu',
  permit_required: 'Potrebna dozvola',
}

export const REQUEST_STATUSES = {
  pending: 'Čeka odluku',
  approved: 'Odobren',
  rejected: 'Odbijen',
}

export const formatDate = (value) => new Date(value).toLocaleDateString('sr-Latn-RS')
export const formatDateTime = (value) =>
  new Date(value).toLocaleString('sr-Latn-RS', { dateStyle: 'short', timeStyle: 'short' })
export const formatRating = (value) => value.toFixed(2).replace('.', ',')
