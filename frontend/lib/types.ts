export type NamedItem = { id: string; name: string; code: string };
export type ResourceType = { id: number; slug: string; name: string };
export type Subject = NamedItem & { branch_id: string; semester_id: number };

export type Meta = {
  branches: NamedItem[];
  colleges: NamedItem[];
  semesters: number[];
  resource_types: ResourceType[];
  subjects: Subject[];
};

export type Resource = {
  id: string;
  title: string;
  resource_type: ResourceType;
  branch: NamedItem;
  semester_id: number;
  subject: NamedItem | null;
  college: NamedItem | null;
  year: number | null;
  file_size: number;
  page_count: number | null;
  published_at: string | null;
};

export type ResourcePage = {
  items: Resource[];
  page: number;
  page_size: number;
  total: number;
};
