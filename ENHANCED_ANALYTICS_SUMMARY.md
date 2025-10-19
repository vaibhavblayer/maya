# Maya Enhanced Analytics System

## 🚀 **New Enhanced Data Structure**

The Maya analytics system has been completely redesigned with better organization, richer insights, and more comprehensive data structures.

## 📊 **Enhanced Data Models**

### **DatabaseOverview** - Complete System Summary

```python
@dataclass
class DatabaseOverview:
    total_problems: int
    total_derived: int
    total_variants: int
    subjects: Dict[str, SubjectStats]
    difficulty: DifficultyStats
    derived_types: DerivedTypeStats
    variants: VariantStats
    activity: ActivityStats
    quality: QualityStats
    generated_at: datetime
```

### **SubjectStats** - Comprehensive Subject Analysis

```python
@dataclass
class SubjectStats:
    name: str
    total_problems: int
    difficulty: DifficultyStats
    derived_types: DerivedTypeStats
    chapters: Dict[str, int]
    topics: Dict[str, int]
    variants: int
    recent_activity: int

    # Computed properties:
    # - chapter_count, topic_count
    # - most_common_chapter, most_common_topic
```

### **DifficultyStats** - Smart Difficulty Analysis

```python
@dataclass
class DifficultyStats:
    easy: int
    medium: int
    hard: int
    unassigned: int

    # Computed properties:
    # - total_with_difficulty, total
    # - distribution_percent (percentages)
```

### **QualityStats** - Database Quality Metrics

```python
@dataclass
class QualityStats:
    problems_with_solutions: int
    problems_with_topics: int
    problems_with_difficulty: int
    problems_with_chapters: int
    avg_topics_per_problem: float
    completeness_score: float  # 0-100 based on metadata completeness
```

### **ActivityStats** - Trend Analysis

```python
@dataclass
class ActivityStats:
    problems_last_7_days: int
    problems_last_30_days: int
    derived_last_7_days: int
    derived_last_30_days: int
    most_active_day: Optional[str]
    creation_trend: str  # "increasing", "decreasing", "stable"
```

## 🎯 **Enhanced Analytics Output**

### **Overview Analytics** - Rich Summary

```json
{
  "status": "ok",
  "type": "overview",
  "timeframe": "all_time",
  "data": {
    "summary": {
      "total_problems": 1,
      "total_derived": 18,
      "total_variants": 0,
      "subject_count": 1,
      "most_popular_subject": "physics"
    },
    "subjects": {
      "physics": {
        "total_problems": 10,
        "chapter_count": 3,
        "topic_count": 8,
        "most_common_chapter": "Kinematics",
        "most_common_topic": "Speed"
      }
    },
    "difficulty": {
      "distribution": { "easy": 1, "medium": 6, "hard": 3, "unassigned": 0 },
      "percentages": { "easy": 10.0, "medium": 60.0, "hard": 30.0 }
    },
    "derived_types": {
      "distribution": {
        "mcq_single": 7,
        "mcq_multi": 2,
        "integer_type": 0,
        "assertion_reason": 7,
        "match_type": 2,
        "subjective_type": 0
      },
      "total": 18,
      "most_common": "mcq_single"
    },
    "activity": {
      "last_7_days": 10,
      "last_30_days": 10,
      "trend": "increasing"
    },
    "quality": {
      "completeness_score": 100.0,
      "problems_with_solutions": 10,
      "problems_with_topics": 10,
      "problems_with_difficulty": 10,
      "avg_topics_per_problem": 1.8
    },
    "generated_at": "2025-10-18T09:00:08.435541"
  }
}
```

### **Enhanced Topic Analytics**

```json
{
  "status": "ok",
  "type": "topics",
  "subject_filter": "physics",
  "data": {
    "Speed": {
      "count": 5,
      "subjects": ["physics"],
      "difficulties": { "1": 1, "2": 3, "3": 1 },
      "chapters": ["Kinematics"],
      "recent_count": 2,
      "popularity_trend": "increasing"
    }
  }
}
```

## 🔧 **New Features**

### **1. Timeframe Analysis**

```bash
maya analytics overview --timeframe last_30_days
maya analytics overview --timeframe this_year
```

**Available timeframes:**

- `all_time` (default)
- `last_7_days`
- `last_30_days`
- `last_90_days`
- `this_year`

### **2. Quality Metrics**

- **Completeness Score**: 0-100% based on metadata completeness
- **Solution Coverage**: How many problems have solutions
- **Topic Coverage**: Problems with topic assignments
- **Average Topics**: Topics per problem ratio

### **3. Activity Trends**

- **Recent Activity**: Problems added in last 7/30 days
- **Creation Trends**: Increasing/decreasing/stable patterns
- **Most Active Periods**: Peak activity identification

### **4. Enhanced Subject Analysis**

- **Chapter Distribution**: Most common chapters per subject
- **Topic Popularity**: Most used topics per subject
- **Difficulty Patterns**: Subject-specific difficulty trends
- **Derived Type Preferences**: Which types are generated most

## 🛠️ **Usage Examples**

### **CLI Commands**

```bash
# Enhanced overview with timeframe
maya analytics overview --timeframe last_30_days

# Detailed subject analysis
maya analytics subjects --detailed

# Topic analysis with trends
maya analytics topics --subject physics --limit 10

# Quality assessment
maya analytics overview --json | jq '.data.quality'
```

### **Tool Commands**

```bash
# Overview with timeframe
echo '{"type": "overview", "timeframe": "last_30_days"}' | maya tool get_statistics --json

# Enhanced topics with trends
echo '{"type": "topics", "subject": "physics", "limit": 5}' | maya tool get_statistics --json
```

### **Chat Integration**

```bash
maya chat
> How is the quality of my database?
> What's the trend in problem creation?
> Show me detailed physics statistics
> What are my most popular topics?
```

## 📈 **Key Improvements**

### **1. Better Organization**

- **Structured Data Models**: Clear, typed data structures
- **Logical Grouping**: Related metrics grouped together
- **Computed Properties**: Automatic calculations and insights

### **2. Richer Insights**

- **Quality Assessment**: Database completeness scoring
- **Trend Analysis**: Activity patterns and growth trends
- **Popularity Metrics**: Most common chapters, topics, types
- **Cross-Subject Analysis**: Comparative insights

### **3. Enhanced Usability**

- **Timeframe Filtering**: Focus on recent activity
- **Percentage Calculations**: Relative distributions
- **Smart Defaults**: Sensible fallbacks and error handling
- **Backward Compatibility**: Legacy system fallback

### **4. Performance Optimized**

- **Efficient Queries**: Optimized database access
- **Caching Ready**: Structured for future caching
- **Scalable Design**: Handles large datasets efficiently

## 🎯 **Your Current Database Insights**

Based on your current data:

**📊 Overview:**

- 1 canonical + 10 physics problems
- 18 derived problems (7 MCQ Single, 7 Assertion Reason, 2 MCQ Multi, 2 Match Type)
- 100% completeness score (excellent metadata quality!)

**📚 Physics Subject:**

- 3 chapters: Kinematics (most common), Rotational Motion, Forces
- 8 topics: Speed (most common), Velocity, Angular momentum, etc.
- Difficulty: 10% Easy, 60% Medium, 30% Hard

**📈 Activity:**

- High recent activity (10 problems in last 30 days)
- Increasing trend
- 1.8 topics per problem (good coverage)

**🎯 Quality:**

- All problems have solutions ✅
- All problems have topics ✅
- All problems have difficulty assigned ✅
- All problems have chapters ✅

## 🚀 **Next Steps**

The enhanced analytics system provides:

1. **Better insights** into your database structure and quality
2. **Trend analysis** to understand growth patterns
3. **Quality metrics** to identify improvement areas
4. **Rich data structures** for building dashboards or reports

Try the new commands and explore the enhanced data structures!
