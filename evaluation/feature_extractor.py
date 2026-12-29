import pandas as pd
import numpy as np
from utils import Normalizer, Bucketizer
from pyparsing import nestedExpr
from datetime import datetime
import time
import json

class TreeNode:

    def __init__(self, dictionary):
        self.level = 0 # root

        self.cost = None
        self.card = None

        self.cost_est = None
        self.card_est = None

        self.table = None
        self.alias = None
        self.index = None

        self.filters = None
        self.join = None

        self.nodeType = None
        self.nodeParallel = None ## for AIMeetsAI
        self.width = None

        self.children = []
        self.parent = None

        # added for bao
        self.buffers = None   
        
        # for plan cost
        self.hash = None
        self.parent_rel = None
        self.join_type = None
        self.sort_key = None
        self.sort_method = None
        self.strategy = None
        self.para_aware = None
        self.command = None
        self.subplan_name = None

        self.__dict__.update(dictionary)

    def update(self,dictionary):
        self.__dict__.update(dictionary)
        
    def __str__(self):
#        return TreeNode.print_nested(self)
        return '{} with {}, {}, {} children'.format(self.nodeType, self.filters, self.join, len(self.children))

    def __repr__(self):
        return self.__str__()

    def print_nested(self): 
        print('--'*self.level+ self.__str__())
        for k in self.children: 
            k.print_nested()


class DatasetInfo:
    
    def __init__(self, dictionary):
        self.max_card = -1
        self.min_card = 99999999
        self.max_cost = -1
        self.min_cost = 99999999
        self.max_cost_est = None
        self.min_cost_est = 0.01
        
        
        self.card_norm = None
        self.cost_norm = None
        self.cost_est_norm = None
        # for plan cost
        self.width_norm = None
        
        self.nodeTypes = []
        self.nodeParallels = []
        
        self.tables = []
        self.aliass = []
        self.indexes = []
        self.joins = []
        
        self.alias2table = {}
        self.table2alias = {}

        self.max_filters = 0
        
        self.column_min_max_vals = {}
        self.columns = []
        
        self.__dict__.update(dictionary)
    
    def update(self, dictionary):
        self.__dict__.update(dictionary)
    
    def get_columns(self, column_min_max_vals):
        self.column_min_max_vals = column_min_max_vals
        self.columns = list(column_min_max_vals.keys())
        # print(f"self.column_min_max_vals: {self.column_min_max_vals}")
        # print(f"self.columns: {self.columns}")
    
    def construct_from_plans(self, plans):
        # for plan cost
        max_card = max_cost = max_cost_est = max_width = 0
        min_card = min_cost = min_cost_est = min_width = 100
        max_filters = 0
  
        # initilize for input data that needs bucketize
        max_startup_cost = max_total_cost = max_plan_rows = max_plan_width = -np.inf
        min_startup_cost = min_total_cost = min_plan_rows = min_plan_width = np.inf

        for root in plans:

            toVisit = [root] #bfs
            while toVisit: 
                node = toVisit.pop(0)
                for child in node.children:
                    toVisit.append(child)

                if node.filters is not None:
                    max_filters = max(max_filters, len(node.filters))

                if node.card is None:
                    print(f"node:{node} does not have actual cardinality")
                    exit(1)
                node.card = float(node.card)
                node.card_est = float(node.card_est)    # plan_rows
                node.cost = float(node.cost)
                node.cost_est = float(node.cost_est)    # total cost

                # added for bucketizer initialization
                node.startup_cost = float(node.startup_cost)
                node.total_cost = float(node.cost_est)
                node.plan_rows = float(node.card_est)
                node.plan_width = float(node.width)


                max_card = max(max_card, node.card, node.card_est)

                # print(f"node.cost type: {type(node.cost)}, value: {node.cost}")
                # print(f"node.cost_est type: {type(node.cost_est)}, value: {node.cost_est}")

                max_cost = max(max_cost, node.cost)
                max_cost_est = max(max_cost_est, node.cost_est)

                max_startup_cost = max(max_startup_cost, node.startup_cost)
                max_total_cost = max(max_total_cost, node.total_cost)
                max_plan_rows = max(max_plan_rows, node.plan_rows)
                max_plan_width = max(max_plan_width, node.plan_width)

                min_card = min(min_card, node.card, node.card_est)
                min_cost = min(min_cost, node.cost)
                min_cost_est = min(min_cost_est, node.cost_est)

                min_startup_cost = min(min_startup_cost, node.startup_cost)
                min_total_cost = min(min_total_cost, node.total_cost)
                min_plan_rows = min(min_plan_rows, node.plan_rows)
                min_plan_width = min(min_plan_width, node.plan_width)

                if node.nodeType not in self.nodeTypes:
                    self.nodeTypes.append(node.nodeType)
                if node.nodeParallel not in self.nodeParallels:
                    self.nodeParallels.append(node.nodeParallel)
                
                
                if node.index is not None and node.index not in self.indexes:
                    self.indexes.append(node.index)
                if node.join is not None and node.join not in self.joins:
                    self.joins.append(node.join)
                if node.table is not None and node.table not in self.tables:
                    self.tables.append(node.table)
                if node.alias is not None and node.alias not in self.aliass: # may have problem for subquery
                    self.aliass.append(node.alias)
                    self.alias2table[node.alias] = node.table
                    self.table2alias[node.table] = node.alias

        # print(f"self.tables: {self.tables}")     
        # print(f"self.aliass: {self.aliass}")
        # print(f"self.indexes: {self.indexes}")
        # print(f"self.joins: {self.joins}")

        # print(f"self.alias2table: {self.alias2table}")
        # print(f"self.table2alias: {self.table2alias}")
        
        self.max_card, self.max_cost, self.max_cost_est = max_card, max_cost, max_cost_est
        self.min_card, self.min_cost, self.min_cost_est = min_card, min_cost, min_cost_est

        print(f"self.max_card:{self.max_card}, self.min_card: {self.min_card}")
        print(f"self.max_cost:{self.max_cost}, self.min_cost: {self.min_cost}")
        print(f"self.max_cost_est:{self.max_cost_est}, self.min_cost_est: {self.min_cost_est}")

        print("Bucketizer initialization:")
        print(f"self.max_startup_cost:{max_startup_cost}, self.min_startup_cost: {min_startup_cost}")
        print(f"self.max_total_cost:{max_total_cost}, self.min_total_cost: {min_total_cost}")
        print(f"self.max_plan_rows:{max_plan_rows}, self.min_plan_rows: {min_plan_rows}")
        print(f"self.max_plan_width:{max_plan_width}, self.min_plan_width: {min_plan_width}")
        print("Bucketizer initialization done.\n")
        
        self.card_norm = Normalizer(np.log(float(min_card) + 0.001), np.log(float(max_card) + 0.001))
        self.cost_norm = Normalizer(np.log(float(min_cost) + 0.001), np.log(float(max_cost) + 0.001))

        self.startup_cost_bucketizer = Bucketizer(min_startup_cost, max_startup_cost, num_buckets=100)
        self.total_cost_bucketizer = Bucketizer(min_total_cost, max_total_cost, num_buckets=100)
        self.plan_rows_bucketizer = Bucketizer(min_plan_rows, max_plan_rows, num_buckets=100)
        self.plan_width_bucketizer = Bucketizer(min_plan_width, max_plan_width, num_buckets=100)

        
        min_cost_est = max(min_cost_est, 0.001)  # Avoid log(0)
        max_cost_est = max(max_cost_est, 0.001)  # Avoid log(0)

        self.cost_est_norm = Normalizer(np.log(float(min_cost_est) + 0.001), np.log(float(max_cost_est) + 0.001))
        print(f"self.card_norm.maxi:{self.card_norm.maxi}, self.card_norm.mini: {self.card_norm.mini}")
        print(f"self.cost_norm.maxi:{self.cost_norm.maxi}, self.cost_norm.mini: {self.cost_norm.mini}")
        print(f"self.cost_est_norm.maxi:{self.cost_est_norm.maxi}, self.cost_est_norm.mini: {self.cost_est_norm.mini}")

        print("\nBucketizer info:\n")
        print(f"self.startup_cost_bucketizer.min_val: {self.startup_cost_bucketizer.min_val}, self.startup_cost_bucketizer.max_val: {self.startup_cost_bucketizer.max_val}")
        print(f"self.total_cost_bucketizer.min_val: {self.total_cost_bucketizer.min_val}, self.total_cost_bucketizer.max_val: {self.total_cost_bucketizer.max_val}")
        print(f"self.plan_rows_bucketizer.min_val: {self.plan_rows_bucketizer.min_val}, self.plan_rows_bucketizer.max_val: {self.plan_rows_bucketizer.max_val}")
        print(f"self.plan_width_bucketizer.min_val: {self.plan_width_bucketizer.min_val}, self.plan_width_bucketizer.max_val: {self.plan_width_bucketizer.max_val}")

        # for plan cost
        # max_width disabled (no node.width values)

        # self.width_norm = Normalizer(np.log(float(min_width) + 0.001), np.log(float(max_width) + 0.001))
        # print(f"self.width_norm.maxi:{self.width_norm.maxi}, self.width_norm.mini: {self.width_norm.mini}")

        # print(f"min_cost {min_cost},max_cost {max_cost}")
        # print(f"min_cost_est {min_cost_est}, max_cost_est {max_cost_est}")
        #TODO: min_width, max_width not changed
        # print(f"min_width {min_width}, max_width {max_width}")

        self.max_filters = max_filters
        print(f"max_filters = {self.max_filters}")


import re
def getAlias(node):
    # For postgresql
    # alias = None
    # if 'Alias' in node:
    #     alias = node['Alias']
    # else:
    #     n = node
    #     while 'parent' in n:
    #         n = n['parent']
    #         if 'Alias' in n:
    #             alias = n['Alias']
    #             break
    # return alias
    
    # For mysql
    alias = None
    if 'Relation Name' in node:  # MySQL often uses 'Relation Name' to indicate the table
        alias = node['Relation Name']
    elif 'Filter' in node:  # Sometimes may infer the alias from the filter
        filter_text = node['Filter']
        # Extract anything within parentheses using regex
        matches = re.findall(r'\(([^)]+)\)', filter_text)
        if matches:
            # Iterate over matches and extract possible table aliases (before the dot)
            for match in matches:
                if '.' in match:
                    alias = match.split('.')[0]  # Extract the table part before the dot
                    break
    if alias:
        alias = alias.replace('(', '').replace(')', '').strip()

    # If no alias is found, try checking the parent nodes
    if alias is None:
        n = node
        while 'parent' in n:
            n = n['parent']
            if 'Relation Name' in n:
                alias = n['Relation Name']
                break
            elif 'Filter' in n:
                filter_text = n['Filter']
                matches = re.findall(r'\(([^)]+)\)', filter_text)
                if matches:
                    for match in matches:
                        if '.' in match:
                            alias = match.split('.')[0]
                            break
                if alias:
                    break
    if alias:
        # alias = alias.replace('<temporary>','temporary').strip()
        alias = alias.replace('(', '').replace(')', '').replace('substr','').replace('sum','').strip()

    return alias


def extractNode(node):    
    # For PostgreSQL   
    # d = {
    #     'nodeType' : node['Node Type'],
    #     'card'     : node['Actual Rows'],
    #     'card_est' : node['Plan Rows'],
    #     'nodeParallel' : node['Node Type'] + '_' + str(node['Parallel Aware']),
    #     'width'    : node['Plan Width'],
    # }

    # For mysql: many missing fields
    d = {
        'nodeType' : node.get('Node Type','Unknown'),
        'card'     : node.get('Actual Rows',0),
        'card_est' : node.get('Plan Rows', 0),
        'nodeParallel' : node.get('Node Type','Unknown') + '_' + str(node.get('Parallel Aware', False)),
        'width': node.get('Plan Width', 0), 
    }
    
    
    alias = getAlias(node)

    # Initialize counters for 'None' and '<temporary>' aliases
    if not hasattr(extractNode, 'none_counter'):
        extractNode.none_counter = 0
    if not hasattr(extractNode, 'temporary_counter'):
        extractNode.temporary_counter = 0

    # Increment the respective counter based on alias value
    if alias is None:
        extractNode.none_counter += 1
    elif alias.strip() == 'None':
        extractNode.none_counter += 1
    elif alias.strip() == '<temporary>':
        extractNode.temporary_counter += 1

    # if alias not in ['customer','lineitem','part','partsupp','nation','region','orders','supplier']:
    #     print(F"alias: {alias}")

    d['alias'] = alias
    
    conds = get_conditions(node, alias)
    join, filters = conds['join'], conds['filters']

    d['filters'] = filters
    d['join'] = join

    # for postgres
    # d['cost'] = node['Actual Total Time']
    # d['cost_est'] = node['Total Cost']
    d['cost'] = node.get('Actual Total Time',0)
    d['cost_est']= node.get('Total Cost', 0) # for mysql
    d['startup_cost'] = node.get('Startup Cost', 0)
    
    if 'Index Name' in node:
        d['index'] = node['Index Name']
    
    if 'Relation Name' in node:
        d['table'] = node['Relation Name']

#     adding for bao
    if 'Buffers' in node:
        d['buffers'] = node['Buffers']
        
    # for plan cost
    if 'Hash Buckets' in node:
        d['hash'] = node['Hash Buckets']
        
    if 'Parent Relationship' in node:
        d['parent_rel'] = node['Parent Relationship'].lower()
        
    if 'Join Type' in node:
        d['join_type'] = node['Join Type'].lower()
        
    if 'Sort Key' in node:
        d['sort_key'] = node['Sort Key']
        
    if 'Sort Method' in node:
        d['sort_method'] = node['Sort Method'].lower()
        
    if 'Strategy' in node:
        d['strategy'] = node['Strategy'].lower()
        
    if 'Parallel Aware' in node:
        d['para_aware'] = node['Parallel Aware']
        
    if 'Command' in node:
        d['command'] = node['Command']
        
    if 'Subplan Name' in node:
        d['subplan_name'] = node['Subplan Name']
         
    return d

def traversePlan(root, level=0):
    if 'Plan' in root:
        root = root['Plan']
    root_node = TreeNode(extractNode(root))

    root_node.level = level
    if 'Plans' in root:
        for child in root['Plans']:
            child['parent'] = root
            node = traversePlan(child, level+1)
            node.parent = root_node
            root_node.children.append(node)
    return root_node   

def get_conditions(json_node, table):
    conds = set()
    ####################################################################
    # join conds
    if 'Hash Cond' in json_node:
        conds.add(json_node['Hash Cond'])
    if 'Join Filter' in json_node:
        conds.add(json_node['Join Filter'])
    if 'Merge Cond' in json_node:
        conds.add(json_node['Merge Cond'])
    # scan conds
    if 'Index Cond' in json_node:
        conds.add(json_node['Index Cond'])
    if 'Filter' in json_node:
        conds.add(json_node['Filter'])
    if 'Recheck Cond' in json_node:
        conds.add(json_node['Recheck Cond'])
    ####################################################################
    joins = []
    filters = []
    for cond in conds:
        res = condPipeline(cond, table)
        if res['joins'] is not None:
            joins.append(res['joins'])
        if len(res['filters']) > 0:
            filters.extend(res['filters'])
    if len(joins) == 0:
        return {
            'join' : 'NA',
            'filters' : filters
        }
    else:
        return {
            'join' : joins[0],
            'filters' : filters
        }

def condPipeline(string, table):
    ll_rep = nestedExpr('(',')').parseString(string).asList()
    flat_rep = flattenConds(ll_rep)
    return formatConds(flat_rep, table)

def flattenConds(rep): # naive flattening
    cons = ['AND','OR']
    ops = ['=','!=','<','>','<=','>=','<>']
    ress = []
    def dfss(rep):
        for r in rep:
            if r in cons:
                continue
            if isinstance(r, list) and len(r)>1 and r[1] in ops:
                ress.append(r)
            elif isinstance(r, list) and len(r)>1:
                dfss(r)
    dfss(rep)
    return ress        

def formatConds(conds, table): # either filter or join
    filters = []
    joins = None
    for cond in conds:
#         print(cond)
        if isinstance(cond[0], list):
#             print(cond[0], cond[2])
############## debugged for tpcds #
            try:
                cond[0] = cond[0][1][0]
            except:
                cond[0] = cond[0][-1][0]
###################################
            if not  isinstance(cond[2],list):
                return {'joins' : None, 'filters' : []}

        # if len(cond) == 3  and not cond[2].isnumeric(): # join #modified
        if len(cond) == 3 and not isinstance(cond[2],list) and not cond[2].isnumeric(): # join
            twoCols = cond[0], cond[2]
            twoCols = [table + '.' + col 
                  if len(col.split('.')) == 1 else col for col in twoCols] 
            joins = ' = '.join(sorted(twoCols))
                
        elif len(cond) > 3 and cond[3] in ['::timestamp', '::date']:
#             print(cond)
#             d = datetime.strptime(cond[2][1:11], '%Y-%m-%d')
            if cond[3] == '::timestamp':
                d = datetime.strptime(cond[2].split("'")[1], '%Y-%m-%d %H:%M:%S')
            else:
                d = datetime.strptime(cond[2].split("'")[1], '%Y-%m-%d')
            filt = [cond[0], cond[1], d.timestamp()]

            filters.append(filt)
            
        elif is_number(cond[2]):
            filt = [cond[0], cond[1], float(cond[2])]
            filters.append(filt)
        
        elif not isinstance(cond[2],list) and cond[2][1:-1].isnumeric(): # filter
            filt = [cond[0], cond[1], int(cond[2][1:-1])]
            filters.append(filt)
        elif not isinstance(cond[2],list) and cond[-1] != '::numeric': # string predicate
            ## do later
            ##TODO continue
            filt = [cond[0], cond[1], cond[2][1:-1]]
            filters.append(filt)
        
    for filt in filters:
        if len(filt[0].split('.'))==1:
            if table is None:
                table = "NA"
            filt[0] = f"{table}.{filt[0]}"
            # filt[0] = '.'.join((table, filt[0]))
#     print(filters, joins)
    return {
        'joins' : joins,
        'filters' : filters
    }

def is_number(s):
    try:
        float(s)
        return True
    except:
        return False


def flattenConds(rep):
    cons = ['AND','OR']
    ops = ['=','!=','<','>','<=','>=','<>']
    ress = []
    def dfss(rep):
        for r in rep:
            if r in cons:
                continue
            if isinstance(r, list) and len(r)>1 and r[1] in ops:
                ress.append(r)
            elif isinstance(r, list) and len(r)>1:
                dfss(r)
    dfss(rep)
    return ress

###############################################################################
# DuckDB plans
#
# A DuckDB plan is DuckDB 1.4.4's JSON query profile (PRAGMA enable_profiling = 'json'): a query-level wrapper
# (latency, rows_returned, query_name, ...; no operator_name) with one child, the operator tree. Every TreeNode field
# below comes from the operator fields plain EXPLAIN prints: operator_name, extra_info (Estimated Cardinality, Table,
# Type, Projections, Filters, Expression, Conditions, Join Type) and children, with the profile's values (a scan's Type
# is 'Index Scan' when DuckDB chose an index scan at run time; plain EXPLAIN prints 'Sequential Scan' for every scan).
# Never read: the execution-measured fields (latency,
# rows_returned, operator_timing, operator_cardinality, operator_rows_scanned, cpu_time, result_set_size, cumulative_*,
# total_bytes_*, blocked_thread_time, system_peak_*) and query_name (the SQL). A table scan's node type follows its
# extra_info 'Type' (Sequential Scan -> Seq Scan, Index Scan -> Index Scan).
# The labels are read from the raw profile by dataset_utils.get_costs (db='duckdb'). DuckDB prints no cost estimate
# and no row width, so cost_est, startup_cost and width are 0; card and cost (execution values in PostgreSQL's
# TreeNodes) are 0.
#
# Conditions are turned into the forms formatConds gives for PostgreSQL: filters [table.column, op, value] (value:
# float for a number, epoch seconds for a DATE / TIMESTAMP literal, else the quoted text) and joins 'a = b' (sorted,
# ' = '-joined, whatever the operator).
#
# Column names. A scan's own Filters name columns of its table. A FILTER's Expression and a join's Conditions print
# each column under its expression's name, and for a join key that can be the name of another column of the key's
# equivalence class (classes of three or more columns): 'Id = Id' for p.OwnerUserId = u.Id, and the range FILTERs
# DuckDB derives from the join's statistics over its inputs carry the same name ('(Id <= 55706)' over the posts scan
# is a range on OwnerUserId). What the plan shows of this is a join condition that prints one name N on both sides
# for columns of different scans: at that join and below it N stays bare (the plan does not say which column it is;
# _duck_trace_names). Otherwise a name outside a scan's own Filters gets the table of the one scan below the node that
# projects it (or of the one table below when its scans print empty Projections, as some TPC-DS scans do), else stays
# bare: 'movie_id' printed over the title scan is no column of title.
###############################################################################

DUCKDB_TO_PG_NODE_TYPE = {
    'SEQ_SCAN': 'Seq Scan',
    'INDEX_SCAN': 'Index Scan',
    'HASH_JOIN': 'Hash Join',
    'NESTED_LOOP_JOIN': 'Nested Loop',
    'MERGE_JOIN': 'Merge Join',
    'FILTER': 'Filter',
    'PROJECTION': 'Projection',
    'HASH_GROUP_BY': 'HashAggregate',
    'PERFECT_HASH_GROUP_BY': 'HashAggregate',
    'ORDER_BY': 'Sort',
    'UNGROUPED_AGGREGATE': 'Aggregate',
    'TOP_N': 'Limit',
    'CROSS_PRODUCT': 'Nested Loop',
    'PIECEWISE_MERGE_JOIN': 'Merge Join',
    'BLOCKWISE_NL_JOIN': 'Nested Loop',
}   # the PostgreSQL names Bao's operator one-hot and E2E-Cost's join branch know; any other operator keeps its name
DUCKDB_SCAN_TYPE = {'Sequential Scan': 'Seq Scan', 'Index Scan': 'Index Scan'}   # a table scan's extra_info 'Type'
# Estimated Cardinality 18446744073709551615 (idx_t max, 2^64 - 1) is DuckDB's value for an estimate it does not have.
# It is read as no estimate, 0, like an operator that prints none; as a number (1.8e19 rows) it would set the top of
# the estimate scaling of every plan.
DUCKDB_NO_ESTIMATE = 2.0 ** 63
_DUCK_NUMBER = re.compile(r'^[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?$')   # a numeric constant: 0.08, 100.00, -5, 1e-05

_DUCK_IDENT = re.compile(r'^[A-Za-z_][A-Za-z0-9_$]*(\.[A-Za-z_][A-Za-z0-9_$]*)?$')   # a column name (never with a space)
_DUCK_REF = re.compile(r'^#\d+$')          # '#0': a column of the other input (DELIM / mark joins), like PostgreSQL's $1
_DUCK_SUBQUERY = 'SUBQUERY'                # the printed result of a subquery, like PostgreSQL's $1 (InitPlan output)
_DUCK_CONST_WORDS = {'NULL', 'TRUE', 'FALSE'}
_DUCK_TYPE = r'[A-Z][A-Z0-9_]*(?: [A-Z][A-Z0-9_]*)*(?:\(\d+(?:,\s*\d+)?\))?'
_DUCK_CAST = re.compile(r'^CAST\((.*) AS ' + _DUCK_TYPE + r'\)$', re.S)
_DUCK_TYPED = re.compile(r"^'((?:[^']|'')*)'::(" + _DUCK_TYPE + r')$', re.S)
_DUCK_QUOTED = re.compile(r"^'((?:[^']|'')*)'$", re.S)
_DUCK_CMP = ('<=', '>=', '!=', '<>', '=', '<', '>')
_DUCK_FLIP = {'<': '>', '>': '<', '<=': '>=', '>=': '<=', '=': '=', '!=': '!=', '<>': '<>'}
_DUCK_NUMERIC_TYPES = ('INTEGER', 'BIGINT', 'SMALLINT', 'TINYINT', 'HUGEINT', 'UBIGINT', 'UINTEGER', 'DOUBLE', 'FLOAT',
                       'REAL', 'DECIMAL', 'NUMERIC')


def duckdb_node_type(node):
    """PostgreSQL-style node type of a DuckDB operator (DuckDB 1.4.4 prints 'SEQ_SCAN ' with a trailing blank). A table
    scan takes its type from extra_info 'Type': 'Index Scan' -> Index Scan, 'Sequential Scan' -> Seq Scan; without
    either value it keeps the operator_name's type."""
    name = str(node.get('operator_name', 'Unknown')).strip()
    node_type = DUCKDB_TO_PG_NODE_TYPE.get(name, name)
    if node_type in ('Seq Scan', 'Index Scan'):
        node_type = DUCKDB_SCAN_TYPE.get((node.get('extra_info') or {}).get('Type'), node_type)
    return node_type


def _duck_top(s):
    """(index, depth) of every character of s outside quotes ('...' with '' escapes, "...") with its parenthesis depth
    before it; quote and parenthesis characters themselves are not yielded."""
    depth, q = 0, None
    for i, ch in enumerate(s):
        if q:
            if ch == q:
                q = None
        elif ch in ("'", '"'):
            q = ch
        elif ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
        else:
            yield i, depth


def _duck_close(s, start):
    """Index of the parenthesis closing the one at s[start] (quote-aware), or -1."""
    depth, q = 0, None
    for i in range(start, len(s)):
        ch = s[i]
        if q:
            if ch == q:
                q = None
        elif ch in ("'", '"'):
            q = ch
        elif ch == '(':
            depth += 1
        elif ch == ')':
            depth -= 1
            if depth == 0:
                return i
    return -1


def _duck_strip(s):
    """s without blanks and without parentheses that enclose all of it."""
    s = s.strip()
    while s.startswith('(') and s.endswith(')') and _duck_close(s, 0) == len(s) - 1:
        s = s[1:-1].strip()
    return s


def _duck_find(s, words):
    """First (index, word) of s where one of `words` starts outside quotes at depth 0, or (None, None)."""
    for i, depth in _duck_top(s):
        if depth == 0:
            for w in words:
                if s.startswith(w, i):
                    return i, w
    return None, None


def _duck_split(s):
    """s split at depth-0 ' AND ' / ' OR ' outside quotes; the AND of 'x BETWEEN a AND b' is not a split point."""
    parts, start, between = [], 0, False
    skip_to = -1
    for i, depth in _duck_top(s):
        if i < skip_to or depth != 0 or s[i] != ' ':
            continue
        if s.startswith(' BETWEEN ', i):
            between = True
        elif s.startswith(' AND ', i):
            if between:
                between = False
            else:
                parts.append(s[start:i])
                start = skip_to = i + 5
        elif s.startswith(' OR ', i):
            parts.append(s[start:i])
            start = skip_to = i + 4
    parts.append(s[start:])
    return [p.strip() for p in parts if p.strip()]


def duckdb_atoms(text, out=None):
    """The predicates of a DuckDB condition text: split at top-level AND / OR (both branches kept, as PostgreSQL's
    flattenConds keeps them), recursing through enclosing parentheses. A leading 'optional: ' (a filter DuckDB's
    optimizer pushed into the scan at plan time) is dropped and its predicate parsed."""
    out = [] if out is None else out
    s = _duck_strip(text)
    if s.startswith('optional: '):
        return duckdb_atoms(s[len('optional: '):], out)
    parts = _duck_split(s)
    if len(parts) > 1:
        for p in parts:
            duckdb_atoms(p, out)
    elif s:
        out.append(s)
    return out


def _duck_uncast(x):
    """CAST(x AS T) -> x (repeatedly), without enclosing parentheses."""
    x = _duck_strip(x)
    while True:
        m = _DUCK_CAST.match(x)
        if not m or _duck_close(x, 4) != len(x) - 1:
            return x
        x = _duck_strip(m.group(1))


def _duck_is_col(x):
    """A column-like operand: a column name, '#N' or SUBQUERY (never qualified, see _duck_qualify)."""
    return (_DUCK_IDENT.match(x) is not None and x.upper() not in _DUCK_CONST_WORDS) or _DUCK_REF.match(x) is not None


def _duck_epoch(v, fmts):
    for f in fmts:
        try:
            return datetime.strptime(v, f).timestamp()
        except ValueError:
            pass
    return None


def duckdb_literal(x):
    """A DuckDB constant as formatConds gives PostgreSQL's: a number -> float; 'd'::DATE / 'ts'::TIMESTAMP -> epoch
    seconds (datetime.strptime(...).timestamp(), as formatConds); a quoted string -> its text between the quotes (int if
    it is all digits, as formatConds' isnumeric branch); NULL / TRUE / FALSE -> the word; otherwise None."""
    x = _duck_uncast(x)
    if _DUCK_NUMBER.match(x):
        return float(x)
    if x.upper() in _DUCK_CONST_WORDS:
        return x
    m = _DUCK_TYPED.match(x)
    if m:
        v, t = m.group(1), m.group(2)
        if t == 'DATE':
            e = _duck_epoch(v, ('%Y-%m-%d',))
            return v if e is None else e
        if t.startswith('TIMESTAMP'):
            e = _duck_epoch(v, ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M:%S.%f', '%Y-%m-%d'))
            return v if e is None else e
        if v.isnumeric():
            return int(v)
        if t.split('(')[0] in _DUCK_NUMERIC_TYPES and _DUCK_NUMBER.match(v):
            return float(v)
        return v
    m = _DUCK_QUOTED.match(x)
    if m:
        v = m.group(1)
        return int(v) if v.isnumeric() else v
    return None


def duckdb_parse_atom(a):
    """One predicate -> [('f', column, op, value)] filters and [('j', left, right)] joins, as PostgreSQL's formatConds
    gives them for the same predicate; [] for what its parser drops too: LIKE (~~, !~~), contains / prefix / suffix and
    other function or arithmetic expressions, IS [NOT] NULL, NOT (...), IN (...) without an operand, Dynamic Filter
    (a placeholder without a value). 'x BETWEEN a AND b' -> x >= a, x <= b; 'x IN (...)' -> x = '(...)' (PostgreSQL's
    '= ANY(...)' gives a '=' filter with a non-numeric value too); 'literal op x' is flipped; two column-like operands
    (also with IS NOT DISTINCT FROM, read as =) are a join."""
    a = a.strip()
    if a.startswith('optional: '):
        a = a[len('optional: '):].strip()
    if not a or a.startswith('NOT ') or a.startswith('NOT(') or a.startswith('Dynamic Filter') or a.startswith('IN ('):
        return []
    if re.search(r'\sIS (NOT )?NULL$', a):
        return []
    if _duck_find(a, ('~~', 'SIMILAR TO', ' GLOB '))[0] is not None:
        return []
    a = a.replace(' IS NOT DISTINCT FROM ', ' = ').replace(' IS DISTINCT FROM ', ' != ')
    i, _ = _duck_find(a, (' BETWEEN ',))
    if i is not None:
        rest = a[i + len(' BETWEEN '):]
        j, _ = _duck_find(rest, (' AND ',))
        col = _duck_uncast(a[:i])
        if j is None or not _DUCK_IDENT.match(col) or col.upper() in _DUCK_CONST_WORDS:
            return []
        lo, hi = duckdb_literal(rest[:j]), duckdb_literal(rest[j + len(' AND '):])
        if lo is None or hi is None:
            return []
        return [('f', col, '>=', lo), ('f', col, '<=', hi)]
    i, _ = _duck_find(a, (' IN (',))
    if i is not None:
        col, lst = _duck_uncast(a[:i]), a[i + len(' IN '):]
        if _DUCK_IDENT.match(col) and col.upper() not in _DUCK_CONST_WORDS and _duck_close(lst, 0) == len(lst) - 1:
            return [('f', col, '=', lst)]
        return []
    i, op = _duck_find(a, _DUCK_CMP)
    if i is None:
        return []
    lhs, rhs = _duck_uncast(a[:i]), _duck_uncast(a[i + len(op):])
    lv, rv = duckdb_literal(lhs), duckdb_literal(rhs)
    if _duck_is_col(lhs) and rv is not None:
        return [('f', lhs, op, rv)]
    if _duck_is_col(rhs) and lv is not None:
        return [('f', rhs, _DUCK_FLIP[op], lv)]
    if _duck_is_col(lhs) and _duck_is_col(rhs):
        return [('j', lhs, rhs)]
    return []


def _duck_scans(node):
    """(table, lower-case projected columns) of every table scan in node's subtree, node included."""
    out, stack = [], [node]
    while stack:
        n = stack.pop()
        ei = n.get('extra_info') or {}
        t = ei.get('Table')
        if isinstance(t, str) and t:
            pr = ei.get('Projections', [])
            pr = pr if isinstance(pr, list) else [pr]
            out.append((t.lower(), {str(p).strip().lower() for p in pr}))
        stack.extend(n.get('children') or [])
    return out


def _duck_trace_names(node):
    """Lower-case names N that a join operator's Conditions print on both sides of a two-column condition ('Id = Id')
    for columns of different scans: N is projected by a scan of each input, and not by one and the same single table
    (a self-join's 'l_orderkey = l_orderkey'). Such a condition shows that one of its sides may be another column of
    the equivalence class printed as N (see the block comment above). Empty for every other operator."""
    ei = node.get('extra_info') or {}
    v = ei.get('Conditions')
    kids = node.get('children') or []
    if v is None or len(kids) < 2:
        return frozenset()
    out, sides = set(), None
    for item in (v if isinstance(v, list) else [v]):
        for atom in duckdb_atoms(str(item)):
            for r in duckdb_parse_atom(atom):
                if (r[0] != 'j' or r[1].lower() != r[2].lower() or '.' in r[1] or not _DUCK_IDENT.match(r[1])
                        or r[1] == _DUCK_SUBQUERY):
                    continue
                if sides is None:
                    sides = (_duck_scans(kids[0]), _duck_scans(kids[1]))
                name = r[1].lower()
                left = {t for t, cols in sides[0] if name in cols}
                right = {t for t, cols in sides[1] if name in cols}
                if left and right and not (len(left) == 1 and left == right):
                    out.add(name)
    return frozenset(out)


def _duck_qualify(col, own_table, scans, trace=frozenset()):
    """table.column for a filter column: a scan's own table; elsewhere, unless the column's name is in `trace`
    (_duck_trace_names of the node and its ancestors), the one scan below the node that projects the column (a FILTER
    sits on one scan), or, when no scan below projects it, the one table below if its scans print no Projections
    (DuckDB prints them empty for some TPC scans: their columns are not known); else the bare name. '#N' and SUBQUERY
    are not columns of a table and stay bare."""
    if '.' in col or not _DUCK_IDENT.match(col) or col == _DUCK_SUBQUERY:
        return col
    if own_table:
        return f"{own_table}.{col}"
    if col.lower() in trace:
        return col
    hit = {t for t, cols in scans if col.lower() in cols}
    if len(hit) == 1:
        return f"{next(iter(hit))}.{col}"
    if not hit and len({t for t, _ in scans}) == 1 and all(not (cols - {''}) for _, cols in scans):
        return f"{scans[0][0]}.{col}"
    return col


def _duck_qualify_side(col, side_scans, trace=frozenset()):
    """table.column for one side of a join condition: the one scanned table of that join input that projects the
    column; else the bare name (two tables of the input project it, or none: an aggregate's or a projection's output),
    and always the bare name when its name is in `trace` (_duck_trace_names of this join and its ancestors: the side
    may be another column of the key's equivalence class printed under that name)."""
    if '.' in col or not _DUCK_IDENT.match(col) or col == _DUCK_SUBQUERY or col.lower() in trace:
        return col
    hit = {t for t, cols in side_scans if col.lower() in cols}
    return f"{next(iter(hit))}.{col}" if len(hit) == 1 else col


def get_conditions_duckdb(node, trace=None):
    """{'join': first join or 'NA' (PostgreSQL's joins[0]), 'filters': [[table.column, op, value], ...]} of one DuckDB
    operator, from extra_info 'Filters' (scans), 'Expression' (FILTER) and 'Conditions' (joins), read in this fixed
    order; each is a string or a list of strings. `trace`: the names _duck_trace_names gives for the node and its
    ancestors (traversePlanDuckDB passes them; None: the node's own), which stay bare outside a scan's own Filters.

    Join keys are table-qualified: DuckDB prints 'id = movie_id'. In a join operator's Conditions the left operand belongs to its first input
    (children[0]) and the right one to its second (children[1]); each side gets the table of the one scan of that input
    that projects the column, else stays bare, and a traced name stays bare ('Id = Id' for p.OwnerUserId = u.Id; see
    _duck_qualify_side). Elsewhere (a FILTER's or a scan's two-column comparison) both sides are qualified as filter
    columns are (_duck_qualify)."""
    if trace is None:
        trace = _duck_trace_names(node)
    ei = node.get('extra_info') or {}
    table = ei.get('Table')
    own = table.lower() if isinstance(table, str) and table else None
    kids = node.get('children') or []
    scans, sides = None, None
    filters, joins = [], []
    for key in ('Filters', 'Expression', 'Conditions'):
        v = ei.get(key)
        if v is None:
            continue
        for item in (v if isinstance(v, list) else [v]):
            for atom in duckdb_atoms(str(item)):
                for r in duckdb_parse_atom(atom):
                    if r[0] == 'j' and key == 'Conditions' and len(kids) >= 2:
                        if sides is None:
                            sides = (_duck_scans(kids[0]), _duck_scans(kids[1]))
                        joins.append(' = '.join(sorted([_duck_qualify_side(r[1], sides[0], trace),
                                                         _duck_qualify_side(r[2], sides[1], trace)])))
                        continue
                    if scans is None and own is None:
                        scans = _duck_scans(node)
                    if r[0] == 'f':
                        filters.append([_duck_qualify(r[1], own, scans, trace), r[2], r[3]])
                    else:
                        joins.append(' = '.join(sorted([_duck_qualify(r[1], own, scans, trace),
                                                         _duck_qualify(r[2], own, scans, trace)])))
    return {'join': joins[0] if joins else 'NA', 'filters': filters}


def extractNodeDuckDB(node, trace=None):
    """TreeNode fields of one DuckDB operator (see the block comment above for what is and is not read); `trace` as
    for get_conditions_duckdb."""
    ei = node.get('extra_info') or {}
    node_type = duckdb_node_type(node)
    try:
        card_est = float(ei.get('Estimated Cardinality', 0))
    except (TypeError, ValueError):
        card_est = 0.0
    if not card_est < DUCKDB_NO_ESTIMATE:      # idx_t max (no estimate), also inf / nan
        card_est = 0.0
    table = ei.get('Table')
    # lower case, as PostgreSQL folds names and long_df_samples.npy is keyed (STATS' col_min_max.csv and
    # histogram_string.csv spell postHistory / postLinks, so filters on those two tables miss them)
    table = table.lower() if isinstance(table, str) and table else None
    conds = get_conditions_duckdb(node, trace)
    d = {
        'nodeType': node_type,
        'nodeParallel': node_type + '_False',
        'card_est': card_est,
        'cost_est': 0,
        'startup_cost': 0,
        'width': 0,
        'card': 0,
        'cost': 0,
        'table': table,
        'alias': table,
        'filters': conds['filters'],
        'join': conds['join'],
    }
    jt = ei.get('Join Type')
    if isinstance(jt, str):
        d['join_type'] = jt.lower()
    return d


def traversePlanDuckDB(root, level=0):
    """TreeNode tree of one DuckDB profile. The query-level wrapper (no operator_name) must have exactly one child, the
    plan's root operator. The JSON is not modified."""
    if 'operator_name' not in root:
        children = root.get('children') or []
        if len(children) != 1:
            raise ValueError(f"DuckDB profile wrapper with {len(children)} children (expected the root operator only)")
        root = children[0]
    return _duck_tree(root, level, frozenset())


def _duck_tree(op, level, trace):
    """TreeNode of operator `op` and its subtree; `trace`: the _duck_trace_names of the ancestors of `op`."""
    trace = trace | _duck_trace_names(op)
    root_node = TreeNode(extractNodeDuckDB(op, trace))
    root_node.level = level
    for child in op.get('children') or []:
        node = _duck_tree(child, level + 1, trace)
        node.parent = root_node
        root_node.children.append(node)
    return root_node
