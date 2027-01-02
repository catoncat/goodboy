#include "relation.h"
#include <stdio.h>

/* A half-program contains only the domains and table visible at that end. */
static void indexer(const Program *p, int first, int n, int receive, int symbols) {
    if (receive) printf("    if (v[0]<0 || v[0]>=%d) return 2;\n    int j=(int)v[0];\n",symbols);
    else puts("    int j=0;");
    for (int i = 0; i < n; ++i) {
        const Axis *a = p->axis+first+i;
        printf("    if (v[%d]<%d || v[%d]>%d) return 2;\n"
               "    j=j*%d+(int)v[%d]-%d;\n",i+receive,a->lo,i+receive,a->hi,
               a->hi-a->lo+1,i+receive,a->lo);
    }
}

void generate(const Model *m, const Partition *plan, int side) {
    const Program *p = &m->p;
    int n = side == 2 ? 1+p->late : side ? p->early : p->early+p->late;
    puts("/* Goodboy. Each line is one tuple of decimal integers. */\n"
         "#include <errno.h>\n#include <stdio.h>\n#include <stdlib.h>\n#include <ctype.h>\n"
         "#include <string.h>");
    if (side != 2) {
        puts("static const unsigned char codes[]={");
        for (int i = 0; i < p->rows; ++i) printf("%d,",plan->group[i]);
        puts("\n};");
    }
    if (side != 1) {
        puts("static const unsigned char actions[]={");
        for (int i = 0; i < plan->count*p->cols; ++i) {
            printf("%u,",(unsigned)m->decisions[i]);
            if ((i+1)%32 == 0) putchar('\n');
        }
        puts("\n};");
    }
    puts("static int process(const long long *v) {");
    if (side == 2) indexer(p,p->early,p->late,1,plan->count);
    else {
        indexer(p,0,p->early,0,0);
        puts("    int message=codes[j];");
        if (!side) {
            puts("    j=message;");
            for (int i = p->early; i < p->early+p->late; ++i) {
                const Axis *a = p->axis+i;
                printf("    if (v[%d]<%d || v[%d]>%d) return 2;\n"
                       "    j=j*%d+(int)v[%d]-%d;\n",i,a->lo,i,a->hi,
                       a->hi-a->lo+1,i,a->lo);
            }
        }
    }
    if (side == 1) puts("    printf(\"%d\\n\",message);");
    else {
        printf("    int answer=%d+actions[j];\n",p->axis[p->early+p->late].lo);
        if (side == 2) puts("    printf(\"%d\\n\",answer);");
        else puts("    printf(\"%d %d\\n\",message,answer);");
    }
    puts("    return fflush(stdout) ? 2 : 0;\n}");
    printf("enum { width=%d };\n",n);
    puts("int main(void) {\n"
         "    char line[2048];\n"
         "    for (;;) {\n"
         "        size_t n=0; int ch;\n"
         "        while ((ch=getchar())!=EOF && ch!='\\n') {\n"
         "            if (!ch || n>=sizeof(line)-1) return 2;\n"
         "            line[n++]=(char)ch;\n"
         "        }\n"
         "        if (ferror(stdin)) return 2;\n"
         "        if (!n && ch==EOF) return 0;\n"
         "        line[n]=0; char *s=line; long long v[width];\n"
         "        for (int i=0;i<width;++i) {\n"
         "            errno=0; char *end; v[i]=strtoll(s,&end,10);\n"
         "            if (errno || s==end || (*end && !isspace((unsigned char)*end))) return 2;\n"
         "            s=end;\n"
         "        }\n"
         "        while (isspace((unsigned char)*s)) ++s;\n"
         "        if (*s || process(v)) return 2;\n"
         "    }\n}");
}
