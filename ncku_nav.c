#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAXV 100000 /* ???å¤§ç??é»???? */
#define MAXE 200000 /* ???å¤§é????¸ï??æ³¨æ??ï¼???¡å????????ä¹? 2ï¼? */
#define INF 1e18

/* ???çµ?æ§?ï¼???°æ?¥ä¸²???ï¼? */
typedef struct
{
    int to;
    double w;
    int next;
} Edge;

/* ç³»é¤¨è³?è¨? */
typedef struct
{
    char name[256];
    double lat;
    double lon;
    int node_id;
} Building;

/* ??¨å?????çµ?æ§? */
Edge edges[MAXE];
int head[MAXV];
int edge_cnt = 0;

double dist_arr[MAXV];
int prev_arr[MAXV];
int visited[MAXV];

Building buildings[1024];
int building_count = 0;
int V = 0; /* ç¯?é»???? */

/* ----------- Binary Min-Heap for Dijkstra ----------- */

typedef struct
{
    int v;
    double dist;
} HeapNode;

HeapNode heap[MAXV + 5];
int heap_size = 0;

void heap_swap(int i, int j)
{
    HeapNode tmp = heap[i];
    heap[i] = heap[j];
    heap[j] = tmp;
}

void heap_up(int idx)
{
    while (idx > 1)
    {
        int p = idx / 2;
        if (heap[p].dist <= heap[idx].dist)
            break;
        heap_swap(p, idx);
        idx = p;
    }
}

void heap_down(int idx)
{
    while (1)
    {
        int l = idx * 2;
        int r = idx * 2 + 1;
        int smallest = idx;
        if (l <= heap_size && heap[l].dist < heap[smallest].dist)
            smallest = l;
        if (r <= heap_size && heap[r].dist < heap[smallest].dist)
            smallest = r;
        if (smallest == idx)
            break;
        heap_swap(idx, smallest);
        idx = smallest;
    }
}

void heap_push(int v, double dist)
{
    if (heap_size + 1 >= MAXV)
    {
        /* å®???¨èµ·è¦?ï¼?å¤????ä¸?å±¤ä??è­? */
        return;
    }
    heap_size++;
    heap[heap_size].v = v;
    heap[heap_size].dist = dist;
    heap_up(heap_size);
}

int heap_empty()
{
    return heap_size == 0;
}

HeapNode heap_pop()
{
    HeapNode res = heap[1];
    heap[1] = heap[heap_size];
    heap_size--;
    if (heap_size > 0)
        heap_down(1);
    return res;
}

/* ----------- Graph å»ºç?????è®???? ----------- */

void init_graph(int n)
{
    V = n;
    for (int i = 0; i < n; i++)
    {
        head[i] = -1;
    }
    edge_cnt = 0;
}

void add_edge(int u, int v, double w)
{
    if (edge_cnt >= MAXE)
    {
        fprintf(stderr, "Too many edges, increase MAXE.\n");
        exit(1);
    }
    edges[edge_cnt].to = v;
    edges[edge_cnt].w = w;
    edges[edge_cnt].next = head[u];
    head[u] = edge_cnt;
    edge_cnt++;
}

/* ??ªç?? nodes.csv ä¾????å¾?ç¯?é»????å¤? idï¼?æ±ºå?? V */
int load_nodes(const char *filename)
{
    FILE *f = fopen(filename, "r");
    if (!f)
    {
        perror("open nodes.csv");
        exit(1);
    }

    char line[256];
    /* è·³é??æ¨?é¡???? */
    if (!fgets(line, sizeof(line), f))
    {
        fclose(f);
        fprintf(stderr, "nodes.csv is empty.\n");
        exit(1);
    }

    int id;
    double lat, lon;
    int max_id = -1;
    while (fgets(line, sizeof(line), f))
    {
        if (sscanf(line, "%d,%lf,%lf", &id, &lat, &lon) == 3)
        {
            if (id > max_id)
                max_id = id;
        }
    }
    fclose(f);

    if (max_id < 0)
    {
        fprintf(stderr, "No valid nodes in nodes.csv.\n");
        exit(1);
    }
    return max_id + 1;
}

/* edges.csv: u,v,weight */
void load_edges(const char *filename)
{
    FILE *f = fopen(filename, "r");
    if (!f)
    {
        perror("open edges.csv");
        exit(1);
    }

    char line[256];
    /* è·³é??æ¨?é¡???? */
    if (!fgets(line, sizeof(line), f))
    {
        fclose(f);
        fprintf(stderr, "edges.csv is empty.\n");
        exit(1);
    }

    int u, v;
    double w;
    while (fgets(line, sizeof(line), f))
    {
        if (sscanf(line, "%d,%d,%lf", &u, &v, &w) == 3)
        {
            if (u >= 0 && u < V && v >= 0 && v < V)
            {
                /* ??¡å?????ï¼??????©æ????? */
                add_edge(u, v, w);
                add_edge(v, u, w);
            }
        }
    }
    fclose(f);
}

/* buildings.csv: name,lat,lon,node_id */
void load_buildings(const char *filename)
{
    FILE *f = fopen(filename, "r");
    if (!f)
    {
        perror("open buildings.csv");
        exit(1);
    }

    char line[512];
    /* è·³é??æ¨?é¡???? */
    if (!fgets(line, sizeof(line), f))
    {
        fclose(f);
        fprintf(stderr, "buildings.csv is empty.\n");
        exit(1);
    }

    while (fgets(line, sizeof(line), f))
    {
        Building b;
        /* è®??????°ç¬¬ä¸????????????? nameï¼???¶å?? lat, lon, node_id */
        if (sscanf(line, "%255[^,],%lf,%lf,%d",
                   b.name, &b.lat, &b.lon, &b.node_id) == 4)
        {
            buildings[building_count++] = b;
            if (building_count >= (int)(sizeof(buildings) / sizeof(buildings[0])))
            {
                fprintf(stderr, "Too many buildings, increase buildings[] size.\n");
                break;
            }
        }
    }
    fclose(f);
}

void show_buildings()
{
    printf("Available buildings:\n");
    for (int i = 0; i < building_count; i++)
    {
        printf("  %2d) %s (node %d)\n",
               i, buildings[i].name, buildings[i].node_id);
    }
}

/* ----------- Dijkstra ----------- */

void dijkstra(int s)
{
    for (int i = 0; i < V; i++)
    {
        dist_arr[i] = INF;
        prev_arr[i] = -1;
        visited[i] = 0;
    }
    dist_arr[s] = 0.0;
    heap_size = 0;
    heap_push(s, 0.0);

    while (!heap_empty())
    {
        HeapNode hn = heap_pop();
        int u = hn.v;
        double d = hn.dist;

        if (visited[u])
            continue;
        visited[u] = 1;
        if (d > dist_arr[u])
            continue;

        for (int e = head[u]; e != -1; e = edges[e].next)
        {
            int v = edges[e].to;
            double w = edges[e].w;
            if (dist_arr[u] + w < dist_arr[v])
            {
                dist_arr[v] = dist_arr[u] + w;
                prev_arr[v] = u;
                heap_push(v, dist_arr[v]);
            }
        }
    }
}

/* å°? prev_arr ???æº¯ç????? pathï¼??????³é?·åº¦
   path[0] = s, path[len-1] = t */
int build_path(int s, int t, int *path)
{
    static int tmp[MAXV];
    int len = 0;
    int cur = t;

    while (cur != -1)
    {
        tmp[len++] = cur;
        if (cur == s)
            break;
        cur = prev_arr[cur];
    }
    if (cur == -1)
    {
        /* ??¡æ?????æº¯å?°èµ·é»?ï¼?è¡¨ç¤ºæ²????è·¯å?? */
        return 0;
    }

    /* ???è½? */
    for (int i = 0; i < len; i++)
    {
        path[i] = tmp[len - 1 - i];
    }
    return len;
}

/* ----------- main ----------- */

int main()
{
    const char *nodes_file = "data/nodes.csv";
    const char *edges_file = "data/edges.csv";
    const char *buildings_file = "data/buildings.csv";
    const char *path_file = "data/path.txt";

    /* 1. è®????ç¯?é»???? */
    int n = load_nodes(nodes_file);
    if (n > MAXV)
    {
        fprintf(stderr, "Number of vertices %d exceeds MAXV %d.\n", n, MAXV);
        return 1;
    }
    init_graph(n);

    /* 2. è®??????? */
    load_edges(edges_file);

    /* 3. è®????ç³»é¤¨è³?è¨? */
    load_buildings(buildings_file);

    if (building_count == 0)
    {
        fprintf(stderr, "No buildings loaded. Check buildings.csv.\n");
        return 1;
    }

    show_buildings();

    int start_idx, end_idx;
    printf("Enter start building index: ");
    if (scanf("%d", &start_idx) != 1 ||
        start_idx < 0 || start_idx >= building_count)
    {
        fprintf(stderr, "Invalid start index.\n");
        return 1;
    }

    printf("Enter end building index: ");
    if (scanf("%d", &end_idx) != 1 ||
        end_idx < 0 || end_idx >= building_count)
    {
        fprintf(stderr, "Invalid end index.\n");
        return 1;
    }

    int s = buildings[start_idx].node_id;
    int t = buildings[end_idx].node_id;

    if (s < 0 || s >= V || t < 0 || t >= V)
    {
        fprintf(stderr, "Start or end node_id out of range.\n");
        return 1;
    }

    printf("Computing shortest path from '%s' to '%s' ...\n",
           buildings[start_idx].name, buildings[end_idx].name);

    dijkstra(s);

    if (dist_arr[t] >= INF / 2)
    {
        printf("No path found between these buildings.\n");
        return 0;
    }

    int *path = (int *)malloc(sizeof(int) * V);
    if (!path)
    {
        fprintf(stderr, "Memory allocation failed.\n");
        return 1;
    }
    int path_len = build_path(s, t, path);
    if (path_len == 0)
    {
        printf("No path found (disconnected).\n");
        free(path);
        return 0;
    }

    printf("Shortest distance: %.2f meters\n", dist_arr[t]);
    printf("Path length (nodes): %d\n", path_len);

    /* 4. è¼¸å?ºå?? data/path.txtï¼?çµ? Python ç¹ªå????? */
    FILE *fp = fopen(path_file, "w");
    if (!fp)
    {
        perror("open path.txt");
        free(path);
        return 1;
    }
    for (int i = 0; i < path_len; i++)
    {
        fprintf(fp, "%d", path[i]);
        if (i + 1 < path_len)
            fprintf(fp, " ");
    }
    fprintf(fp, "\n");
    fclose(fp);

    printf("Path saved to %s\n", path_file);

    free(path);
    system("pause");
    return 0;
}
