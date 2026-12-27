export interface Person {
  id: number;
  name: string;
  username: string;
}

export const PEOPLE = {
  alex: { id: 1, name: 'Alex', username: 'alex' },
  mia: { id: 2, name: 'Mia', username: 'mia' },
} satisfies Record<string, Person>;

export type PersonId = keyof typeof PEOPLE;

export const friendOf = (id: PersonId): PersonId => (id === 'alex' ? 'mia' : 'alex');
