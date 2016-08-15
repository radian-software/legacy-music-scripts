(defproject find-unloved "0.1.0-SNAPSHOT"
  :description "Finds unloved albums in my iTunes library"
  :dependencies [[org.clojure/clojure "1.8.0"]
                 [clj-time "0.12.0"]
                 [com.github.bdesham/clj-plist "0.10.0"]]
  :main find-unloved.core
  :target-path "target/%s"
  :profiles {:uberjar {:aot :all}})
