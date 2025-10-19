# Maya Data Model & Organization Analysis

## 🏗️ **Core Architecture Overview**

Maya uses a sophisticated hierarchical data model that separates **canonical problems** from their **derived variants** and **problem variants**.

## 📊 **Database Schema Structure**

### **1. Core Problem Model**
```sql
-- Main problem table (canonical problems)
problems:
  id: String(48)              -- e.g., "phy_e6304672-66e0-476f-aeaa-c3e4af6a0054"
  subject: String(32)         -- "physics", "math", "biology"
  chapter: String(128)        -- "Rotational Motion", "Kinematics"
  topics: JSON                -- ["Moment of inertia", "Angular momentum"]
  difficulty: Integer         -- 1 (Easy), 2 (Medium), 3 (Hard)
  tags: JSON                  -- ["NEET", "JEE", "competitive"]
  concepts_used: JSON         -- ["conservation laws", "rotational dynamics"]
  idea_used: Text             -- Core concept/approach description
  version: Integer            -- Problem version (for updates)
  created_at, updated_at      -- Timestamps
```

### **2. Original Problem Form**
```sql
-- Original problem content
problem_originals:
  problem_id: String(48)      -- FK to problems.id
  form_type: String(32)       -- "mcq_single", "subjective", etc.
  exam_tags: JSON             -- ["NEET 2018", "JEE Main"]
  exam_type: String(64)       -- "NEET", "JEE", "Board"
  problem_text: Text          -- LaTeX formatted problem statement
  options: JSON               -- MCQ options (if applicable)
  answer_raw: Text            -- Raw answer (if provided)
  solution_text: Text         -- Detailed solution
  created_by: String(64)      -- Author/source
```

### **3. Derived Problems**
```sql
-- AI-generated problem variants
derived_problems:
  problem_id: String(48)      -- FK to problems.id
  derived_type: String(32)    -- "mcq_single", "mcq_multi", "integer_type", etc.
  status: String(16)          -- "draft", "accepted", "rejected"
  version: Integer            -- Version of this derived type
  prompt_version: String(64)  -- AI prompt version used
  payload: JSON               -- Type-specific content (see below)
  review_notes: Text          -- Human review feedback
  pdf_path: String(256)       -- Generated PDF location
  pdf_hash: String(128)       -- PDF content hash
  thumbnail_path: String(256) -- Preview image
```

### **4. Problem Variants**
```sql
-- Relationship between problem variants
problem_variants:
  parent_problem_id: String(48)  -- Original problem
  child_problem_id: String(48)   -- Variant problem
  relation_type: String(32)      -- "numerical_change", "context_change", etc.
```

## 🎯 **Problem Type System**

### **Problem Form Types**
```python
class ProblemFormType(str, enum.Enum):
    SUBJECTIVE = "subjective"           # Open-ended questions
    MCQ_SINGLE = "mcq_single"          # Single correct answer
    MCQ_MULTI = "mcq_multi"            # Multiple correct answers
    INTEGER = "integer_type"            # Numerical answer
    ASSERTION_REASON = "assertion_reason" # Statement + reasoning
    MATCH_TYPE = "match_type"          # Column matching
    SUBJECTIVE_TYPE = "subjective_type" # Derived subjective
```

### **Subject Classification**
```python
class Subject(str, enum.Enum):
    PHYSICS = "physics"    # Prefix: "phy_"
    MATH = "math"         # Prefix: "mat_"  
    BIOLOGY = "biology"   # Prefix: "bio_"
```

## 🔧 **Naming Conventions**

### **Problem ID Structure**
```
Format: {subject_prefix}_{uuid}
Examples:
  - phy_e6304672-66e0-476f-aeaa-c3e4af6a0054  (Physics)
  - mat_a1b2c3d4-e5f6-7890-abcd-ef1234567890  (Math)
  - bio_12345678-9abc-def0-1234-567890abcdef  (Biology)

Validation:
  - Must contain underscore separator
  - Prefix must match known subject (phy, mat, bio)
  - UUID part ensures uniqueness
```

### **Column Naming**
- **Snake Case**: `problem_id`, `created_at`, `derived_type`
- **Descriptive**: `answer_raw`, `solution_text`, `review_notes`
- **Consistent Prefixes**: `pdf_path`, `pdf_hash`, `thumbnail_path`

## 📝 **Answer Management by Type**

### **1. MCQ Single Choice**
```json
{
  "stem": "Problem statement without options",
  "options": {
    "A": "Rotational kinetic energy",
    "B": "Angular momentum", 
    "C": "Moment of inertia",
    "D": "Angular velocity"
  },
  "answer": "B",  // Single correct option
  "solution": "Detailed explanation...",
  "metadata": {...}
}
```

### **2. MCQ Multiple Choice**
```json
{
  "stem": "Problem statement",
  "options": {
    "A": "Option A text",
    "B": "Option B text",
    "C": "Option C text", 
    "D": "Option D text"
  },
  "answer": ["B", "C"],  // Multiple correct options
  "correct_answers": ["B", "C"],
  "solution": "Explanation...",
  "metadata": {...}
}
```

### **3. Integer Type**
```json
{
  "stem": "Calculate the value...",
  "answer": 42,  // Numerical answer
  "unit": "m/s",  // Optional unit
  "tolerance": 0.1,  // Acceptable error range
  "solution": "Step-by-step calculation...",
  "metadata": {...}
}
```

### **4. Assertion-Reason**
```json
{
  "assertion": "Statement A is true",
  "reason": "Because of reason R",
  "options": {
    "A": "Both A and R are true, R explains A",
    "B": "Both A and R are true, R doesn't explain A", 
    "C": "A is true, R is false",
    "D": "A is false, R is true"
  },
  "answer": "A",
  "correct_combination": "A",
  "explanation": "Detailed analysis...",
  "metadata": {...}
}
```

### **5. Match Type**
```json
{
  "stem": "Match the following",
  "premises": {
    "P": "Item 1",
    "Q": "Item 2", 
    "R": "Item 3",
    "S": "Item 4"
  },
  "matches": {
    "1": "Match for P",
    "2": "Match for Q",
    "3": "Match for R", 
    "4": "Match for S"
  },
  "answer": "(P-1, Q-2, R-3, S-4)",
  "solution": "Matching explanation...",
  "metadata": {...}
}
```

### **6. Subjective**
```json
{
  "stem": "Explain the concept of...",
  "answer": "Expected answer points",
  "marking_scheme": {
    "total_marks": 5,
    "breakdown": [
      {"point": "Definition", "marks": 1},
      {"point": "Explanation", "marks": 2},
      {"point": "Example", "marks": 2}
    ]
  },
  "solution": "Model answer...",
  "metadata": {...}
}
```

## 🔄 **Derived Problem Workflow**

### **Status Lifecycle**
```
draft → accepted/rejected
  ↓
(if accepted) → published/archived
```

### **Version Management**
- Each derived type can have multiple versions
- Version increments for updates/improvements
- Latest version used by default
- Historical versions preserved

### **Payload Structure**
All derived problems use a flexible `payload` JSON field containing:
- **Common Fields**: `stem`, `answer`, `solution`, `metadata`
- **Type-Specific Fields**: `options`, `premises`, `assertion`, etc.
- **Generated Fields**: `question_text`, `rationale`, `explanation`

## 🔗 **Variant Relationships**

### **Relation Types**
```python
# Variant generation strategies
RELATION_TYPES = [
    "numerical_change",    # Different numbers/values
    "context_change",      # Different scenario/setting
    "concept_change",      # Different physics concept
    "mixed_change",        # Multiple changes
    "concept_calculus"     # Calculus-based variant
]
```

### **Variant Hierarchy**
```
Original Problem (phy_123)
├── Numerical Variant (phy_124) 
├── Context Variant (phy_125)
└── Concept Variant (phy_126)
    └── Sub-variant (phy_127)
```

## 📊 **Current Database State**

Based on your analytics:

### **Problem Distribution**
- **Total**: 1 canonical + 10 physics problems
- **Subject**: 100% Physics
- **Chapters**: 3 (Kinematics, Rotational Motion, Forces)
- **Topics**: 8 unique topics
- **Difficulty**: 10% Easy, 60% Medium, 30% Hard

### **Derived Problems**
- **Total**: 18 derived problems
- **Types**: MCQ Single (7), Assertion Reason (7), MCQ Multi (2), Match Type (2)
- **Status**: All in "draft" status
- **Coverage**: Multiple types per canonical problem

### **Quality Metrics**
- **Completeness**: 100% (excellent!)
- **Solutions**: All problems have solutions
- **Topics**: All problems have topic assignments (avg 1.8 per problem)
- **Metadata**: Complete difficulty and chapter assignments

## 🎯 **Strengths of Current Model**

### **1. Flexible Schema**
- JSON fields allow type-specific data
- Extensible without schema changes
- Rich metadata support

### **2. Clear Separation**
- Canonical vs derived problems
- Original form vs generated variants
- Content vs metadata

### **3. Audit Trail**
- Version tracking
- Status management
- Creation timestamps
- Review workflow

### **4. Scalable Design**
- Efficient queries with proper indexing
- Relationship management
- Bulk operations support

## 🚀 **Recommendations for Improvement**

### **1. Answer Standardization**
```python
# Standardized answer format
class AnswerFormat(BaseModel):
    value: Union[str, int, float, List[str]]
    type: AnswerType  # "single_choice", "multiple_choice", "numerical", etc.
    unit: Optional[str] = None
    tolerance: Optional[float] = None
    explanation: Optional[str] = None
```

### **2. Enhanced Metadata**
```python
# Richer problem metadata
class EnhancedMetadata(BaseModel):
    cognitive_level: str  # "remember", "understand", "apply", "analyze"
    time_estimate: int    # Expected solving time in minutes
    prerequisites: List[str]  # Required concepts
    learning_objectives: List[str]
    bloom_taxonomy: str
```

### **3. Better Validation**
- Answer format validation per type
- Option consistency checks
- Solution completeness scoring
- Metadata quality metrics

The current Maya data model is well-designed with clear separation of concerns, flexible schema, and comprehensive tracking. The naming conventions are consistent and the answer management system handles different problem types appropriately.