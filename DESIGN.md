# MetricForge Design Document

This document explains the architectural decisions and design rationale behind MetricForge, with a focus on the separation of planning and execution.

## Table of Contents

- [Why Separate Planning and Execution?](#why-separate-planning-and-execution)
- [Architecture Overview](#architecture-overview)
- [Planning Phase](#planning-phase)
- [Execution Phase](#execution-phase)
- [Benefits of Separation](#benefits-of-separation)
- [Tradeoffs and Considerations](#tradeoffs-and-considerations)
- [Future Optimizations](#future-optimizations)

## Why Separate Planning and Execution?

The separation of planning and execution is one of the most important architectural decisions in MetricForge. This pattern is inspired by:

- **SQL Query Engines**: SQL parsers create query plans, which are then optimized and executed
- **Apache Spark**: Logical plans are created, optimized, then converted to physical plans
- **Database Systems**: Query planners analyze queries and create execution strategies

### The Core Insight

**"What" vs. "How"**

- **Planning** answers: *What* operations are needed? What aggregations? What filters? What groupings?
- **Execution** answers: *How* do we perform these operations? In memory? Via SQL? In parallel?

By separating these concerns, we gain:
1. **Optimization opportunities**: Plans can be analyzed and optimized before execution
2. **Multiple execution strategies**: The same plan can be executed in-memory, via SQL, or distributed
3. **Testability**: Plans can be tested independently of execution
4. **Extensibility**: New execution strategies can be added without changing planning logic

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    User Query                                │
│  metrics=[Metric(...)], dimensions=[...], time_window=... │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    Query Planner                             │
│  - Analyzes metrics                                         │
│  - Extracts aggregations, groupings, filters               │
│  - Determines dependencies                                  │
│  - Creates ExecutionPlan                                    │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │ExecutionPlan │  (Abstract, implementation-agnostic)
                    └──────┬───────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                 Aggregation Engine                           │
│  - Receives ExecutionPlan                                   │
│  - Executes aggregations                                    │
│  - Applies filters and groupings                            │
│  - Returns results                                          │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
                    ┌──────────────┐
                    │   Results    │
                    └──────────────┘
```

## Planning Phase

The **QueryPlanner** takes metric definitions and creates an **ExecutionPlan**.

### What the Planner Does

1. **Analyzes Metrics**: Understands what each metric needs
   - What aggregations? (sum, count, ratio, etc.)
   - What dimensions? (channel, country, etc.)
   - What time window? (7d, 30d, etc.)

2. **Extracts Operations**: Breaks down metrics into operations
   - **AggregationOperations**: What to aggregate and how
   - **GroupingOperations**: How to group data
   - **TimeFilters**: What time range to include
   - **FilterConditions**: Other filters to apply

3. **Analyzes Dependencies**: Determines execution order
   - Ratio metrics need numerator and denominator computed first
   - Some metrics may depend on others

4. **Organizes Execution Stages**: Groups metrics by execution order
   - Stage 0: Independent metrics
   - Stage 1: Metrics that depend on Stage 0
   - And so on...

5. **Identifies Shared Operations**: Finds opportunities for optimization
   - Multiple metrics with same dimensions → can share grouping
   - Multiple metrics with same time window → can share filtering

### ExecutionPlan Structure

```python
@dataclass
class ExecutionPlan:
    metric_plans: List[MetricPlan]      # One plan per metric
    reference_time: datetime             # For time window calculations
    execution_stages: Dict[int, List[str]]  # Metrics grouped by stage
    shared_groupings: Set[str]           # Dimensions shared across metrics
    shared_filters: List[FilterCondition]  # Filters shared across metrics
```

The plan is **abstract** - it describes operations, not implementations:
- "Sum revenue grouped by channel" (not "SELECT SUM(revenue) GROUP BY channel")
- "Filter to last 7 days" (not "WHERE timestamp > ...")

## Execution Phase

The **AggregationEngine** takes an **ExecutionPlan** and executes it.

### What the Engine Does

1. **Receives Plan**: Gets the ExecutionPlan from the planner

2. **Executes by Stage**: Processes metrics in dependency order
   - Stage 0 metrics first
   - Then Stage 1 metrics (which can use Stage 0 results)
   - And so on...

3. **For Each Metric**:
   - Applies time filters
   - Applies other filters
   - Groups data by dimensions
   - Performs aggregations
   - Returns results

4. **Uses Storage Adapter**: Works with any storage backend
   - In-memory: Direct list operations
   - Pandas: DataFrame operations
   - DuckDB: SQL generation and execution

### Execution Flow

```
For each execution stage:
    For each metric in stage:
        1. Get data (via StorageAdapter)
        2. Apply time filter
        3. Apply other filters
        4. Group by dimensions
        5. For each group:
            - Extract values from expression
            - Perform aggregation
        6. Collect results
```

## Benefits of Separation

### 1. Optimization Opportunities

**Before execution**, the plan can be analyzed and optimized:

```python
# Example: Planner identifies shared operations
plan = planner.plan([metric1, metric2, metric3])

# All three metrics use same dimensions and time window
# → Can filter and group once, then compute all three metrics
```

Future optimizations:
- **Predicate pushdown**: Push filters to storage layer
- **Shared scans**: Read data once for multiple metrics
- **Join optimization**: Optimize dimension joins
- **Caching**: Cache intermediate results

### 2. Multiple Execution Strategies

The same plan can be executed in different ways:

```python
# In-memory execution
engine.execute(plan, dataset=data)

# SQL execution (future)
sql_engine.execute(plan, connection=db_conn)

# Distributed execution (future)
spark_engine.execute(plan, spark_session=spark)
```

### 3. Testability

Plans can be tested independently:

```python
def test_planning_ratio_metric():
    planner = QueryPlanner()
    metric = Metric(expression="a / b", aggregation="ratio", ...)
    plan = planner.plan([metric])
    
    # Test plan structure without executing
    assert len(plan.metric_plans) == 1
    assert len(plan.metric_plans[0].aggregations) == 2  # numerator + denominator
```

Execution can be tested with simple plans:

```python
def test_execution_simple_sum():
    plan = create_simple_plan()  # Direct plan creation
    results = engine.execute(plan, dataset=data)
    assert results["total"] == 100
```

### 4. Extensibility

New execution strategies can be added without changing planning:

```python
# Future: Add SQL execution
class SQLEngine:
    def execute(self, plan: ExecutionPlan, connection):
        sql = self._plan_to_sql(plan)  # Convert plan to SQL
        return connection.execute(sql)
```

### 5. Debugging and Explainability

Plans can be inspected and explained:

```python
plan = planner.plan(metrics)
print(plan.explain())  # Shows what operations will be performed
```

This is valuable for:
- Understanding query behavior
- Debugging performance issues
- Educating users about metric computation

## Tradeoffs and Considerations

### Complexity

**Tradeoff**: Separation adds architectural complexity.

**Mitigation**: 
- Clear interfaces between components
- Well-documented data structures
- Examples and tests

**Verdict**: Worth it. The complexity is manageable and the benefits are significant.

### Performance Overhead

**Tradeoff**: Two-phase execution (planning then execution) adds overhead.

**Mitigation**:
- Planning is fast (just data structure creation)
- Plans can be cached
- Overhead is negligible compared to data processing

**Verdict**: Overhead is minimal and acceptable.

### Plan Size

**Tradeoff**: Plans can be large for complex queries.

**Mitigation**:
- Plans are in-memory data structures (not serialized)
- Only created when needed
- Can be optimized to reduce size

**Verdict**: Not a concern for typical use cases.

### Learning Curve

**Tradeoff**: Users need to understand planning vs. execution.

**Mitigation**:
- Public API hides the complexity
- Users interact with MetricForge, not planner/engine directly
- Documentation explains the concepts

**Verdict**: Acceptable. The separation is an implementation detail for most users.

## Future Optimizations

The separation enables several future optimizations:

### 1. Query Optimization

```python
class OptimizedPlanner(QueryPlanner):
    def plan(self, metrics):
        plan = super().plan(metrics)
        return self.optimize(plan)  # Analyze and optimize
    
    def optimize(self, plan):
        # Merge shared operations
        # Reorder for efficiency
        # Push down filters
        return optimized_plan
```

### 2. SQL Generation

```python
class SQLPlanner:
    def plan_to_sql(self, plan: ExecutionPlan) -> str:
        # Convert abstract plan to SQL
        # Handles all the complexity of SQL generation
        return sql_query
```

### 3. Distributed Execution

```python
class DistributedEngine:
    def execute(self, plan: ExecutionPlan, cluster):
        # Break plan into tasks
        # Distribute across cluster
        # Collect and merge results
        return results
```

### 4. Plan Caching

```python
class CachedPlanner(QueryPlanner):
    def plan(self, metrics):
        cache_key = self._cache_key(metrics)
        if cache_key in self._cache:
            return self._cache[cache_key]
        
        plan = super().plan(metrics)
        self._cache[cache_key] = plan
        return plan
```

### 5. Plan Analysis

```python
class PlanAnalyzer:
    def analyze(self, plan: ExecutionPlan):
        return {
            "estimated_cost": self._estimate_cost(plan),
            "bottlenecks": self._find_bottlenecks(plan),
            "optimization_suggestions": self._suggest_optimizations(plan)
        }
```

## Conclusion

The separation of planning and execution is a **fundamental architectural decision** that enables:

- ✅ Optimization before execution
- ✅ Multiple execution strategies
- ✅ Better testability
- ✅ Extensibility
- ✅ Debugging and explainability

While it adds some complexity, the benefits far outweigh the costs. This pattern is proven in production systems (SQL engines, Spark, etc.) and positions MetricForge for future growth and optimization.

## Interview Talking Points

When discussing this design in interviews, emphasize:

1. **Separation of Concerns**: Planning answers "what", execution answers "how"
2. **Optimization Opportunities**: Plans can be analyzed and optimized before execution
3. **Extensibility**: New execution strategies can be added without changing planning
4. **Testability**: Plans and execution can be tested independently
5. **Industry Patterns**: This follows patterns from SQL engines, Spark, and database systems
6. **Future-Proof**: Enables future optimizations (SQL generation, distributed execution, caching)

This demonstrates:
- **System Design Skills**: Understanding of query engine architecture
- **Tradeoff Analysis**: Ability to evaluate pros and cons
- **Forward Thinking**: Planning for future requirements
- **Industry Knowledge**: Familiarity with established patterns

