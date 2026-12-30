<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useData, withBase } from 'vitepress'
import HeroPainting from './HeroPainting.vue'
import FeatureSection from './features/FeatureSection.vue'
import SearchDemo from './features/SearchDemo.vue'
import BiblioDemo from './features/BiblioDemo.vue'
import VerificationDemo from './features/VerificationDemo.vue'
import ReviewDemo from './features/ReviewDemo.vue'
import { pageSnap } from './features/pageSnap'

const { lang } = useData()
const zh = computed(() => lang.value.startsWith('zh'))
const t = (en: string, cn: string) => zh.value ? cn : en
const link = (path: string) => withBase((zh.value ? '/zh/' : '/') + path)
// On large screens the home page moves one section at a time (features/features.css, features/pageSnap.ts).
let stopSnap: (() => void) | undefined
onMounted(() => { document.documentElement.classList.add('ps-snap'); stopSnap = pageSnap() })
onBeforeUnmount(() => { document.documentElement.classList.remove('ps-snap'); stopSnap?.() })
const sources = computed(() => ['OpenAlex', 'arXiv', 'Crossref', 'DataCite', 'Semantic Scholar', 'PubMed', 'Google Scholar', 'OpenReview', 'Web of Science',
  t('Wanfang Data', '万方数据'), t('NSSD', '国家哲社科期刊数据库'), t('Chinese Medical Journals', '中华医学期刊库')])
// The names stay on one row and scroll only when the row is wider than the page.
const strip = ref<HTMLElement>()
const scrolling = ref(false)
let stripObserver: ResizeObserver | undefined
onMounted(() => {
  const measure = () => {
    const set = strip.value?.querySelector<HTMLElement>('.ps-sources-set')
    if (strip.value && set) scrolling.value = set.scrollWidth > strip.value.clientWidth
  }
  // Watch the names too: web fonts can widen them after the strip has its size.
  stripObserver = new ResizeObserver(measure)
  for (const element of [strip.value, strip.value?.querySelector('.ps-sources-set')]) if (element) stripObserver.observe(element)
  measure()
})
onBeforeUnmount(() => stripObserver?.disconnect())
</script>

<template>
  <main class="ps-home" id="main-content">
    <section class="ps-hero" aria-labelledby="hero-heading">
      <HeroPainting />
      <div class="ps-hero-body ps-container">
        <div>
          <a class="ps-release" :href="link('changelog')"><span class="ps-release-dot" />{{ t('Introducing PaperSeek 1.2.0-rc2', '认识 PaperSeek 1.2.0-rc2') }}<span aria-hidden="true">↗</span></a>
          <h1 id="hero-heading">{{ t('Follow the question.', '从问题出发，') }}<br>{{ t('Find the evidence.', '找到研究的线索。') }}</h1>
        </div>
        <div class="ps-hero-side">
          <p class="ps-hero-description">{{ t('Build a reading list, explore how papers connect, check your references and draft a literature review.', '从研究问题出发，找到值得阅读的文献，探索引用关系，核对参考文献，再把证据整理成综述。') }}</p>
          <div class="ps-actions">
            <a class="ps-button ps-button-primary" href="https://paperseek.app/">{{ t('Start researching', '开始研究') }}<span aria-hidden="true">↗</span></a>
            <a class="ps-button" :href="link('get-started/local')">{{ t('Run it yourself', '在本地运行') }}<span aria-hidden="true">→</span></a>
          </div>
        </div>
      </div>
      <a ref="strip" class="ps-sources" :class="{ 'is-scrolling': scrolling }" :href="link('guide/sources')" :aria-label="t('Supported scholarly sources', '支持的学术数据源')">
        <div class="ps-sources-track">
          <div v-for="copy in (scrolling ? 2 : 1)" :key="copy" class="ps-sources-set" :aria-hidden="copy > 1 || undefined">
            <span v-for="source in sources" :key="source">{{ source }}</span>
          </div>
        </div>
      </a>
    </section>

    <div class="ps-features">
      <FeatureSection id="feature-search" index="01" :eyebrow="t('Literature search', '文献检索')"
        :title="t('Ask a question. Get a reading list.', '提出问题，得到一份阅读清单。')"
        :body="t('PaperSeek turns your question into search strategies, refines them over several rounds, follows citations, and ranks every candidate with a reason you can read.', 'PaperSeek 把研究问题转化为检索式，多轮迭代、沿引用扩展，再为每篇候选文献评分，并写明排序理由。')"
        :points="[t('Twelve scholarly sources, from OpenAlex to Wanfang Data', '十二个学术数据源，从 OpenAlex 到万方数据'), t('Every stage of the search visible while it runs', '检索的每个阶段都实时可见'), t('A score and a written reason for each paper', '每篇文献都有评分和排序理由')]"
        :href="link('guide/search')" :link-text="t('How search works', '了解检索流程')">
        <SearchDemo :zh="zh" />
      </FeatureSection>
      <FeatureSection id="feature-biblio" index="02" :eyebrow="t('Bibliometrics', '文献计量')" reverse
        :title="t('See the shape of the field.', '看清一个领域的全貌。')"
        :body="t('Analyse the whole retrieved corpus, not only the top results: publication trends, venues, authors and countries, with keyword topics and bibliographic coupling generated on demand.', '分析实际获取的完整候选集，而不只是排在前面的结果：发表趋势、期刊、作者与国家地区，并按需生成关键词主题与文献耦合网络。')"
        :points="[t('Distributions across years, venues, authors and countries', '年份、期刊、作者与国家地区分布'), t('Keyword co-occurrence networks', '关键词共现网络'), t('Shared-reference networks between papers', '基于共同参考文献的文献耦合网络')]"
        :href="link('guide/bibliometrics')" :link-text="t('Explore bibliometrics', '了解文献计量')">
        <BiblioDemo :zh="zh" />
      </FeatureSection>
      <FeatureSection id="feature-verification" index="03" :eyebrow="t('Reference verification', '文献核验')" :badge="t('Experimental', '实验性')"
        :title="t('Which references need a closer look?', '哪些引文还需要核对？')"
        :body="t('Paste your references or upload a file. PaperSeek checks each citation against scholarly records and shows you where the details differ.', '粘贴参考文献或上传题录文件，PaperSeek 会逐条查询学术数据源，把引文和来源记录并排展示，标出需要核对的字段。')"
        :points="[t('Look up papers by title, DOI, PMID or arXiv ID', '按题名、DOI、PMID 或 arXiv 编号查找原文记录'), t('Compare the online year with the journal issue year', '区分在线发表年和正式卷期年'), t('Filter by result and export a report with sources', '按核验结果筛选，导出附有来源的报告')]"
        :href="link('guide/verification')" :link-text="t('How to check references', '了解文献核验')">
        <VerificationDemo :zh="zh" />
      </FeatureSection>
      <FeatureSection id="feature-review" index="04" :eyebrow="t('Literature review', '文献综述')" :badge="t('Experimental', '实验性')" reverse
        :title="t('From evidence to a draft you can check.', '从证据到可核对的综述初稿。')"
        :body="t('Choose the papers. PaperSeek quotes evidence from each abstract, proposes an outline for you to confirm, then writes section by section. Every citation leads back to the sentence it came from.', '选定文献后，PaperSeek 从每篇摘要中摘取证据，生成供你确认的大纲，再逐节撰写正文。每条引用都能追溯到出处的原句。')"
        :points="[t('Evidence quoted from each abstract and checked against it', '证据摘自每篇摘要，并与原文核对'), t('An outline you review before any writing starts', '先确认大纲，再开始写作'), t('Export to Word, Markdown or BibTeX', '导出为 Word、Markdown 或 BibTeX')]"
        :href="link('guide/reviews')" :link-text="t('Meet the review workflow', '了解综述流程')"
        :note="t('Animated illustrations of the workflow. Your results depend on the question, source and model you choose.', '流程动画示意。实际结果取决于研究问题、数据源和所选模型。')">
        <ReviewDemo :zh="zh" />
      </FeatureSection>

      <section class="ps-feature ps-container reverse ps-start" aria-labelledby="start-heading">
        <div class="ps-feature-copy">
          <p class="ps-feature-eyebrow"><span>05</span>{{ t('Make it yours', '选择适合你的方式') }}</p>
          <h2 id="start-heading">{{ t('Your research.', '你的研究，') }}<br>{{ t('Your way of working.', '用你习惯的方式。') }}</h2>
          <p class="ps-feature-body">{{ t('Use PaperSeek in your browser or run it on your own machine. You choose where to keep your work and which models to use.', '在浏览器里使用 PaperSeek，或在自己的设备上运行。由你决定研究成果存在哪里、使用哪些模型。') }}</p>
        </div>
        <div class="ps-choice-grid">
          <article class="ps-choice">
            <p class="ps-eyebrow">PaperSeek Online</p>
            <h3>{{ t('Open a tab. Follow an idea.', '打开浏览器，开始探索。') }}</h3>
            <p>{{ t('Sign in for free daily credits during the public beta, or use your own model key. Your search history and reviews stay with your account.', '公测期间，登录后每天可获得免费积分，也可以使用自己的模型密钥。检索历史和综述保存在你的账户中。') }}</p>
            <div class="ps-actions">
              <a class="ps-button ps-button-primary" href="https://paperseek.app/">{{ t('Open PaperSeek', '打开 PaperSeek') }} ↗</a>
              <a class="ps-text-link" :href="link('get-started/online')">{{ t('Read the online guide', '阅读在线版指南') }} →</a>
            </div>
          </article>
          <article class="ps-choice">
            <p class="ps-eyebrow">Community Edition</p>
            <h3>{{ t('A workspace of your own.', '在自己的设备上研究。') }}</h3>
            <p>{{ t('Run the open-source app locally or with Docker. Connect your own models and keep your history and files on storage you control.', '本地安装或使用 Docker 部署。配置自己的模型，把历史与文件保存在自己管理的存储中。') }}</p>
            <div class="ps-actions">
              <a class="ps-button" :href="link('get-started/local')">{{ t('Install Community', '安装社区版') }} →</a>
              <a class="ps-text-link" :href="link('developers/skill')">{{ t('Use the Agent Skill', '使用 Agent Skill') }} →</a>
            </div>
          </article>
        </div>
        <nav class="ps-resource-links" aria-labelledby="resources-heading">
          <h3 class="ps-eyebrow" id="resources-heading">{{ t('A good place to start', '从这里继续') }}</h3>
          <a :href="link('get-started/local')">{{ t('Your first search', '开始第一次检索') }} <span aria-hidden="true">→</span></a>
          <a :href="link('guide/models')">{{ t('Find your model setup', '选择模型与排序方式') }} <span aria-hidden="true">→</span></a>
          <a :href="link('reference/troubleshooting')">{{ t('Troubleshoot common issues', '排查常见问题') }} <span aria-hidden="true">→</span></a>
          <a href="https://github.com/paperseek/paperseek">{{ t('Join us on GitHub', '在 GitHub 参与贡献') }} <span aria-hidden="true">↗</span></a>
        </nav>
      </section>
    </div>
  </main>
</template>
