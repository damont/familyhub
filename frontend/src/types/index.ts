// Mirrors the API's response shapes (api/schemas/dto). The UI only displays these.

export interface User {
  id: string
  name: string
  email: string
}

export interface Ingredient {
  raw: string
  quantity?: string | null
  unit?: string | null
  name?: string | null
  note?: string | null
  group?: string | null
}

export interface Step {
  text: string
  group?: string | null
}

export interface RecipeSource {
  kind: 'manual' | 'url' | 'image' | 'agent'
  url?: string | null
  site?: string | null
  author?: string | null
  import_id?: string | null
}

export interface Recipe {
  id: string
  title: string
  description: string | null
  ingredients: Ingredient[]
  steps: Step[]
  prep_minutes: number | null
  cook_minutes: number | null
  total_minutes: number | null
  servings: string | null
  tags: string[]
  cuisine: string | null
  notes: string | null
  source: RecipeSource
  photo_ids: string[]
  favorite: boolean
  rating: number | null
  needs_review: boolean
  created_at: string
  updated_at: string
}

export interface RecipeSummary {
  id: string
  title: string
  description: string | null
  tags: string[]
  total_minutes: number | null
  ingredient_count: number
  cover_photo_id: string | null
  favorite: boolean
  rating: number | null
  needs_review: boolean
  site: string | null
  created_at: string
}

export interface RecipeList {
  items: RecipeSummary[]
  total: number
  skip: number
  limit: number
}

export interface TagCount {
  tag: string
  count: number
}

export type ImportStatus = 'queued' | 'processing' | 'done' | 'failed'

export interface RecipeImport {
  id: string
  kind: 'url' | 'image'
  status: ImportStatus
  url: string | null
  photo_ids: string[]
  recipe_id: string | null
  method: string | null
  message: string | null
  created_at: string
  updated_at: string
}

/** What the form sends to create or update a recipe. */
export interface RecipeInput {
  title: string
  description: string | null
  ingredients: { raw: string }[]
  steps: { text: string }[]
  prep_minutes: number | null
  cook_minutes: number | null
  servings: string | null
  tags: string[]
  notes: string | null
}

export interface ChildGroup { id: string; name: string; abbreviation: string; color: string }
export interface Settings { child_groups: ChildGroup[]; default_months_out: number }

export interface WeekendPlan { title: string; description?: string | null; day: string; time?: string | null }
export type WeekdayEvent = WeekendPlan
export interface SportsEvent { child_name: string; sport: string; day: string; time: string; location: string }

export interface Week {
  week_start: string
  week_end: string
  children_present: string[]
  weekend_plans: WeekendPlan[]
  weekday_events: WeekdayEvent[]
  sports: SportsEvent[]
  notes: string | null
  has_html_page: boolean
  html_page_updated_at: string | null
  camps: { child_name: string; camp_name: string; status: string }[]
  meals: { date: string; title: string; recipe_id: string | null }[]
}

export type CampStatus = 'idea' | 'waitlist' | 'booked' | 'paid' | 'not_needed'

export interface Camp {
  id: string
  name: string
  url: string | null
  location: string | null
  ages: string | null
  hours: string | null
  cost_per_week: number | null
  registration_opens: string | null
  deposit_due: string | null
  deposit_amount: number | null
  notes: string | null
}

export interface CampSlot {
  child_id: string
  week_start: string
  camp_id: string | null
  camp_name: string | null
  status: CampStatus
  note: string | null
}

export interface Deadline { date: string; camp_id: string; camp_name: string; kind: string; amount: number | null }

export interface CampPlan {
  start: string
  end: string
  weeks: string[]
  children: ChildGroup[]
  slots: CampSlot[]
  gaps: { child_id: string; week_start: string }[]
  booked_cost: number
  deadlines: Deadline[]
}

export interface Meal { date: string; title: string; recipe_id: string | null; note: string | null }
export interface ShoppingItem { id: string; text: string; checked: boolean; recipe_id: string | null }

export type TripItemKind = 'booking' | 'idea' | 'todo' | 'packing'
export interface TripItem { id: string; kind: TripItemKind; title: string; detail: string | null; cost: number | null; done: boolean }

export interface Trip {
  id: string
  name: string
  start_date: string | null
  end_date: string | null
  travelers: string | null
  budget: number | null
  notes: string | null
  items: TripItem[]
  spent: number
}

export interface Today {
  date: string
  events: { title: string; time: string | null; detail: string | null; kind: string }[]
  dinner: { date: string; title: string; recipe_id: string | null } | null
  week: Week
  deadlines: Deadline[]
  next_trip: Trip | null
  camp_gaps: number
}

export interface FamilyInfo { id: string; name: string; members: { id: string; name: string; email: string }[] }
